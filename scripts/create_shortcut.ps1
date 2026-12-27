# Cria (ou atualiza) o atalho "Tradutor Twitch" na área de trabalho, com o ícone.
$root = Split-Path -Parent $PSScriptRoot
$desktop = [Environment]::GetFolderPath('Desktop')
$s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $desktop 'Tradutor Twitch.lnk'))
$s.TargetPath = Join-Path $root '.venv\Scripts\pythonw.exe'
$s.Arguments = 'main.py'
$s.WorkingDirectory = $root
$s.IconLocation = (Join-Path $root 'assets\icon.ico') + ',0'
$s.Save()
Write-Host 'Atalho criado na área de trabalho.'
