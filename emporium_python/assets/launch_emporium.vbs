Option Explicit
Dim sh, http, running, i, u, target
Set sh = CreateObject("WScript.Shell")
u = "http://127.0.0.1:1443/"
target = ChrW(34) & ChrW(67) & ChrW(58) & ChrW(92) & ChrW(85) & ChrW(115) & ChrW(101) & ChrW(114) & ChrW(115) & ChrW(92) & ChrW(1090) & ChrW(1090) & ChrW(1090) & ChrW(1090) & ChrW(92) & ChrW(65) & ChrW(112) & ChrW(112) & ChrW(68) & ChrW(97) & ChrW(116) & ChrW(97) & ChrW(92) & ChrW(76) & ChrW(111) & ChrW(99) & ChrW(97) & ChrW(108) & ChrW(92) & ChrW(80) & ChrW(114) & ChrW(111) & ChrW(103) & ChrW(114) & ChrW(97) & ChrW(109) & ChrW(115) & ChrW(92) & ChrW(80) & ChrW(121) & ChrW(116) & ChrW(104) & ChrW(111) & ChrW(110) & ChrW(92) & ChrW(80) & ChrW(121) & ChrW(116) & ChrW(104) & ChrW(111) & ChrW(110) & ChrW(51) & ChrW(49) & ChrW(53) & ChrW(92) & ChrW(112) & ChrW(121) & ChrW(116) & ChrW(104) & ChrW(111) & ChrW(110) & ChrW(119) & ChrW(46) & ChrW(101) & ChrW(120) & ChrW(101) & ChrW(34) & ChrW(32) & ChrW(45) & ChrW(109) & ChrW(32) & ChrW(97) & ChrW(112) & ChrW(112) & ChrW(46) & ChrW(109) & ChrW(97) & ChrW(105) & ChrW(110)
sh.CurrentDirectory = ChrW(69) & ChrW(58) & ChrW(92) & ChrW(101) & ChrW(109) & ChrW(112) & ChrW(111) & ChrW(114) & ChrW(105) & ChrW(117) & ChrW(109) & ChrW(92) & ChrW(101) & ChrW(109) & ChrW(112) & ChrW(111) & ChrW(114) & ChrW(105) & ChrW(117) & ChrW(109) & ChrW(95) & ChrW(112) & ChrW(121) & ChrW(116) & ChrW(104) & ChrW(111) & ChrW(110)
Set http = CreateObject("MSXML2.ServerXMLHTTP.6.0")
running = False
On Error Resume Next
http.open "GET", u, False
http.setTimeouts 400, 400, 400, 400
http.send
If Err.Number = 0 Then running = True
Err.Clear
On Error GoTo 0
If Not running Then
    sh.Run target, 0, False
    For i = 1 To 40
        WScript.Sleep 400
        On Error Resume Next
        http.open "GET", u, False
        http.setTimeouts 400, 400, 400, 400
        http.send
        If Err.Number = 0 Then Err.Clear : Exit For
        Err.Clear
        On Error GoTo 0
    Next
End If
On Error Resume Next
sh.Run u, 1, False
If Err.Number <> 0 Then
    sh.Run "explorer.exe", 1, False
    WScript.Sleep 700
    sh.Run u, 1, False
End If