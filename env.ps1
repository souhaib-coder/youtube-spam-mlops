# Charge .env dans ce terminal : .\env.ps1 (à relancer dans chaque nouveau terminal)
Get-Content .env | Where-Object { $_ -match '^\w+=.' } | ForEach-Object { $k, $v = $_ -split '=', 2; Set-Item "env:$k" $v }
