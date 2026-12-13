Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = "C:\TorahTypeset_Release"
sh.Run """C:\Program Files\nodejs\node.exe"" ""C:\TorahTypeset_Release\ui-server.js"" --silent", 0, False