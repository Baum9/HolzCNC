Option Explicit
Dim shell, desktop
Set shell = CreateObject("WScript.Shell")
desktop = shell.SpecialFolders("Desktop")
CreateLink "Fraesauftraege", "\\VBOXSVR\HOLZCNC"
CreateLink "S4M-Rueckgabe", "\\VBOXSVR\HOLZCNC_OUT"
MsgBox "Die beiden Ordner sind auf dem XP-Desktop verknuepft.", vbInformation, "HolzCNC"

Sub CreateLink(label, target)
    Dim link
    Set link = shell.CreateShortcut(desktop & "\" & label & ".lnk")
    link.TargetPath = target
    link.Save
End Sub
