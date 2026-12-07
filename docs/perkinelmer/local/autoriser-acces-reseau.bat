@echo off
rem A lancer UNE fois en tant qu administrateur pour que les tablettes du reseau puissent acceder au serveur.
netsh http add urlacl url=http://+:8765/ sddl=D:(A;;GX;;;WD)
netsh advfirewall firewall add rule name="PM signature server 8765" dir=in action=allow protocol=TCP localport=8765 profile=private,domain
echo.
echo Termine. Lancez ensuite : demarrer-serveur-signature.bat -Lan
ipconfig ^| findstr /i "IPv4"
pause
