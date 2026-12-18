# Capture troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| No USBPcap interfaces in Wireshark | USBPcap not installed, or no restart | Re-run the Wireshark installer with "Install USBPcap" ticked, then restart Windows |
| USBPcap entries, none show the unit | BOSS driver missing, or unit on a hub | Install the WAZA Tube Amp Expander driver, plug the unit straight into the computer |
| Editor can't find the unit | Driver missing, or unit was switched on after the editor opened | Close the editor, check the driver, switch the unit on, open the editor again |
| Recording is tiny (a few KB) | Wrong USBPcap port, or recording started after the load | Find the port that lists the unit; start recording before pressing load |
| Recording is huge (hundreds of MB) | "Capture from all devices" left on | Untick it and tick only the unit |
| Saved as .pcap instead of .pcapng | Wrong format chosen in Save As | Save again choosing pcapng |
