Dim py, script, shell, fso
py = "C:\Users\10347\AppData\Local\Programs\Python\Python312\pythonw.exe"
script = Left(WScript.ScriptFullName, InStrRev(WScript.ScriptFullName, "\")) & "bgi_batch.py"
Set fso = CreateObject("Scripting.FileSystemObject")
If Not fso.FileExists(py) Then py = "pythonw.exe"
Set shell = CreateObject("WScript.Shell")
shell.Run """" & py & """ """ & script & """", 1, False
