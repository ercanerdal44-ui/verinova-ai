Set oShell = CreateObject("WScript.Shell")
oShell.CurrentDirectory = "C:\Users\localadmin\Claude\Projects\NEBIM AI\patron-dashboard\sync-agent"
oShell.Run "C:\NebimAI\venv\Scripts\python.exe sync.py", 0, False
