"""Finding IRs online: the free-pack catalog, importing downloaded packs, and
the TONE3000 community library (https://www.tone3000.com).

Nothing here re-hosts anyone's IRs. The catalog only links to each maker's
own page, and TONE3000 files are fetched with your own TONE3000 sign-in,
under each tone's own licence.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from . import irlib
from .model import config_dir, data_dir

CATALOG_URL = "https://raw.githubusercontent.com/anotherwildo/tae-control/main/catalog/ir-packs.json"
BUNDLED = Path(__file__).resolve().parent / "data" / "ir-packs.json"
UA = "TAE-Control/0.3 (+https://github.com/anotherwildo/tae-control)"
MAX_WAV = 20 * 1024 * 1024        # ignore anything bigger: not a cab IR
MAX_FILES = 2000


# ------------------------------------------------------------- catalog
def _get(url: str, headers: dict | None = None, data: bytes | None = None,
         timeout: float = 15.0) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def load_catalog(online: bool = True) -> tuple[dict, str]:
    """(catalog, where it came from). Tries GitHub for the latest list, then
    the last copy fetched, then the copy shipped with the app."""
    cache = data_dir() / "ir-packs.json"
    if online:
        try:
            cat = json.loads(_get(CATALOG_URL, timeout=6))
            if isinstance(cat.get("packs"), list):
                cache.write_text(json.dumps(cat, indent=1), encoding="utf-8")
                return cat, "online"
        except (OSError, ValueError):
            pass
    for path, where in ((cache, "saved copy"), (BUNDLED, "built-in list")):
        try:
            return json.loads(path.read_text(encoding="utf-8")), where
        except (OSError, ValueError):
            continue
    return {"packs": []}, "none"


def packs_for(catalog: dict, instrument: str) -> list[dict]:
    """instrument: 'all', 'guitar' or 'bass'."""
    out = []
    for p in catalog.get("packs", []):
        inst = p.get("instrument", "guitar")
        if instrument == "all" or inst == instrument or inst == "both":
            out.append(p)
    return out


# -------------------------------------------------------------- import
def safe_name(text: str, limit: int = 60) -> str:
    s = re.sub(r"['\u2019`]", "", text)
    s = re.sub(r"[^\w .,()+-]", "_", s, flags=re.UNICODE).strip(" ._")
    return (s or "IR")[:limit]


def import_archive(path: str | Path, library: Path, prefix: str = "") -> tuple[list[Path], list[str]]:
    """Copy every usable WAV out of a downloaded .zip (or a single .wav) into
    the library as '<prefix> - <name>.wav'. Returns (imported, skipped)."""
    path = Path(path)
    imported: list[Path] = []
    skipped: list[str] = []
    tmp = data_dir() / "incoming"
    tmp.mkdir(parents=True, exist_ok=True)

    def take(name: str, data: bytes):
        stem = safe_name(Path(name).stem)
        out = tmp / f"{safe_name(prefix) + ' - ' if prefix else ''}{stem}.wav"
        out.write_bytes(data)
        try:
            imported.append(irlib.import_file(out, library))
        except irlib.WavError as e:
            skipped.append(f"{name}: {e}")
        finally:
            out.unlink(missing_ok=True)

    if path.suffix.lower() == ".wav":
        take(path.name, path.read_bytes())
        return imported, skipped
    if not zipfile.is_zipfile(path):
        raise ValueError("That isn't a .zip or .wav file")
    with zipfile.ZipFile(path) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        for i in infos[:MAX_FILES]:
            name = i.filename.replace("\\", "/")
            if "__MACOSX/" in name or Path(name).name.startswith("._"):
                continue
            if not name.lower().endswith(".wav"):
                continue
            if i.file_size > MAX_WAV:
                skipped.append(f"{name}: too big for a cab IR")
                continue
            take(name, z.read(i))
        if len(infos) > MAX_FILES:
            skipped.append(f"only the first {MAX_FILES} files were looked at")
    return imported, skipped


# ------------------------------------------------------------ TONE3000
T3K_API = "https://www.tone3000.com/api/v1"
T3K_SITE = "https://www.tone3000.com"


class T3KError(Exception):
    pass


@dataclass
class Tone:
    id: int
    title: str
    creator: str
    description: str
    license: str
    irs: int
    downloads: int
    url: str
    avatar: str = ""
    makes: list = field(default_factory=list)

    @classmethod
    def from_api(cls, d: dict) -> "Tone":
        user = d.get("user") or {}
        makes = [m.get("name", m) if isinstance(m, dict) else str(m) for m in d.get("makes") or []]
        return cls(
            id=int(d["id"]), title=d.get("title") or "Untitled",
            creator=user.get("username") or "unknown",
            description=(d.get("description") or "").strip(),
            license=str(d.get("license") or "t3k"),
            irs=int(d.get("irs_count") or d.get("models_count") or 0),
            downloads=int(d.get("downloads_count") or 0),
            url=d.get("url") or f"{T3K_SITE}/tones/{d['id']}",
            avatar=user.get("avatar_url") or user.get("avatar") or "",
            makes=makes)


LICENSES = {
    "t3k": "TONE3000 licence: use freely, don't re-share the files",
    "cc-by": "CC BY: credit the creator",
    "cc-by-nc": "CC BY-NC: credit the creator, non-commercial",
    "cc0": "CC0: no restrictions",
}


def _items(d):
    """The list inside an API reply, whatever it's called."""
    if isinstance(d, list):
        return d
    for key in ("data", "items", "tones", "models", "results"):
        if isinstance(d.get(key), list):
            return d[key]
    return []


class Tone3000:
    """Minimal client: device sign-in, IR search and IR download.

    Needs a publishable key (the client_id) from tone3000.com/api, stored in
    TAE Control's settings. The secret key is never used here."""

    def __init__(self, client_id: str):
        self.client_id = client_id.strip()
        self.token_file = config_dir() / "tone3000.json"
        self.tokens = self._load()

    # tokens
    def _load(self) -> dict:
        try:
            return json.loads(self.token_file.read_text())
        except (OSError, ValueError):
            return {}

    def _save(self):
        tmp = self.token_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.tokens))
        tmp.chmod(0o600)
        tmp.replace(self.token_file)

    @property
    def signed_in(self) -> bool:
        return bool(self.tokens.get("access_token"))

    def sign_out(self):
        self.tokens = {}
        self.token_file.unlink(missing_ok=True)

    def _store(self, d: dict):
        if "access_token" not in d:
            raise T3KError(d.get("error_description") or d.get("error") or "sign-in failed")
        self.tokens = {"access_token": d["access_token"],
                       "refresh_token": d.get("refresh_token", self.tokens.get("refresh_token")),
                       "expires_at": time.time() + float(d.get("expires_in") or 3600) - 60}
        self._save()

    # HTTP
    def _post_form(self, path: str, fields: dict) -> dict:
        body = urllib.parse.urlencode(fields).encode()
        try:
            raw = _get(T3K_API + path, {"Content-Type": "application/x-www-form-urlencoded",
                                        "Accept": "application/json"}, body)
        except urllib.error.HTTPError as e:
            raw = e.read()
        try:
            return json.loads(raw or b"{}")
        except ValueError as e:
            raise T3KError("TONE3000 sent an unexpected reply") from e

    def _auth_headers(self) -> dict:
        if not self.signed_in:
            raise T3KError("Sign in to TONE3000 first")
        if time.time() > self.tokens.get("expires_at", 0) and self.tokens.get("refresh_token"):
            self._store(self._post_form("/oauth/token", {
                "grant_type": "refresh_token", "refresh_token": self.tokens["refresh_token"],
                "client_id": self.client_id}))
        return {"Authorization": f"Bearer {self.tokens['access_token']}", "Accept": "application/json"}

    def _get_json(self, path: str, params: dict) -> dict:
        url = f"{T3K_API}{path}?{urllib.parse.urlencode(params)}"
        try:
            return json.loads(_get(url, self._auth_headers()))
        except urllib.error.HTTPError as e:
            if e.code == 401:
                self.sign_out()
                raise T3KError("Your TONE3000 sign-in expired. Sign in again.") from e
            if e.code == 429:
                raise T3KError("TONE3000 asked us to slow down. Try again in a minute.") from e
            raise T3KError(f"TONE3000 error {e.code}") from e
        except (OSError, ValueError) as e:
            raise T3KError(f"Couldn't reach TONE3000: {e}") from e

    # device sign-in (RFC 8628)
    def start_sign_in(self) -> dict:
        if not self.client_id:
            raise T3KError("Add your TONE3000 publishable key first")
        d = self._post_form("/oauth/device_authorization", {"client_id": self.client_id})
        if "device_code" not in d:
            raise T3KError(d.get("error_description") or d.get("error") or "TONE3000 refused the key")
        return d

    def poll_sign_in(self, device_code: str) -> str:
        """'ok', 'pending', 'slow_down', or raises."""
        d = self._post_form("/oauth/token", {
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
            "device_code": device_code, "client_id": self.client_id})
        err = d.get("error")
        if err in ("authorization_pending", "slow_down"):
            return "pending" if err == "authorization_pending" else "slow_down"
        if err:
            raise T3KError(d.get("error_description") or err)
        self._store(d)
        return "ok"

    # search and download
    def search(self, query: str, instrument: str = "all", page: int = 1) -> tuple[list[Tone], int]:
        q = query.strip()
        if instrument == "bass" and "bass" not in q.lower():
            q = (q + " bass").strip()
        params = {"format": "ir", "page": page, "page_size": 25}
        if q:
            params["query"] = q
        d = self._get_json("/tones/search", params)
        items = _items(d)
        tones = [Tone.from_api(t) for t in (items or []) if isinstance(t, dict) and "id" in t]
        total_pages = int(d.get("total_pages") or 1) if isinstance(d, dict) else 1
        return tones, total_pages

    def ir_files(self, tone_id: int) -> list[dict]:
        d = self._get_json("/models", {"tone_id": tone_id, "page_size": 300})
        items = _items(d)
        return [m for m in items or [] if isinstance(m, dict) and m.get("model_url")]

    def download_tone(self, tone: Tone, library: Path, progress=lambda i, n: None) -> tuple[list[Path], list[str]]:
        files = self.ir_files(tone.id)
        if not files:
            raise T3KError("That tone has no downloadable IR files")
        imported, skipped = [], []
        tmp = data_dir() / "incoming"
        tmp.mkdir(parents=True, exist_ok=True)
        for n, m in enumerate(files):
            progress(n, len(files))
            try:
                data = _get(m["model_url"], self._auth_headers(), timeout=60)
            except (OSError, T3KError) as e:
                skipped.append(f"{m.get('name', '?')}: {e}")
                continue
            if data[:4] == b"PK\x03\x04":            # some uploads are zips
                z = tmp / f"t3k-{tone.id}-{n}.zip"
                z.write_bytes(data)
                try:
                    got, bad = import_archive(z, library, f"{tone.title} ({tone.creator})")
                    imported += got
                    skipped += bad
                finally:
                    z.unlink(missing_ok=True)
                continue
            name = safe_name(f"{tone.title} ({tone.creator}) - {m.get('name') or m['id']}", 120)
            out = tmp / (name if name.lower().endswith(".wav") else name + ".wav")
            out.write_bytes(data[:MAX_WAV])
            try:
                imported.append(irlib.import_file(out, library))
            except irlib.WavError as e:
                skipped.append(f"{m.get('name', '?')}: {e}")
            finally:
                out.unlink(missing_ok=True)
        progress(len(files), len(files))
        return imported, skipped
