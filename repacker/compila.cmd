@echo off
cd /d "%~dp0"
set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" echo Manca .NET Framework 4 & pause & exit /b 1
"%CSC%" /nologo /platform:x64 /target:winexe /out:BBS_Repacker.exe /r:System.Windows.Forms.dll /r:System.Drawing.dll Program.cs Form1.cs Form1.Designer.cs
if errorlevel 1 (echo ERRORE: compilazione non riuscita) else (echo Fatto: BBS_Repacker.exe)
pause
