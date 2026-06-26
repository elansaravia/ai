$ErrorActionPreference = "Stop"

$width = 78
$height = 24
$paddleHeight = 5
$winScore = 7
$frameMs = 33

$playerY = [int]($height / 2 - $paddleHeight / 2)
$cpuY = [double]($height / 2 - $paddleHeight / 2)
$playerScore = 0
$cpuScore = 0
$paused = $false
$running = $true
$message = "W/S move  P pause  R reset  Q quit"

function Reset-Ball {
    param([int]$Direction)
    $script:ballX = [double]([int]($script:width / 2))
    $script:ballY = [double]([int]($script:height / 2))
    $script:ballDx = [double](1.25 * $Direction)
    $script:ballDy = [double]((Get-Random -Minimum -45 -Maximum 46) / 100)
}

function Reset-Game {
    $script:playerY = [int]($script:height / 2 - $script:paddleHeight / 2)
    $script:cpuY = [double]($script:height / 2 - $script:paddleHeight / 2)
    $script:playerScore = 0
    $script:cpuScore = 0
    $script:message = "Game reset"
    Reset-Ball -Direction @(-1, 1)[(Get-Random -Minimum 0 -Maximum 2)]
}

function Bounce-FromPaddle {
    param(
        [double]$PaddleY,
        [int]$Direction
    )

    $relative = ($script:ballY - ($PaddleY + $script:paddleHeight / 2)) / ($script:paddleHeight / 2)
    $speed = [Math]::Min([Math]::Abs($script:ballDx) + 0.08, 2.25)
    $script:ballDx = $Direction * $speed
    $script:ballDy = [Math]::Max(-1.2, [Math]::Min(1.2, $relative * 0.9))

    if ([Math]::Abs($script:ballDy) -lt 0.05) {
        $script:ballDy = @(-0.25, 0.25)[(Get-Random -Minimum 0 -Maximum 2)]
    }
}

function Handle-Input {
    while ([Console]::KeyAvailable) {
        $key = [Console]::ReadKey($true).Key
        switch ($key) {
            "Q" { $script:running = $false }
            "P" {
                $script:paused = -not $script:paused
                $script:message = if ($script:paused) { "Paused" } else { "Playing" }
            }
            "R" { Reset-Game }
            "W" { $script:playerY = [Math]::Max(1, $script:playerY - 2) }
            "S" { $script:playerY = [Math]::Min($script:height - $script:paddleHeight - 1, $script:playerY + 2) }
            "UpArrow" { $script:playerY = [Math]::Max(1, $script:playerY - 2) }
            "DownArrow" { $script:playerY = [Math]::Min($script:height - $script:paddleHeight - 1, $script:playerY + 2) }
        }
    }
}

function Update-Cpu {
    $target = $script:ballY - $script:paddleHeight / 2
    if ($target -gt $script:cpuY + 0.4) {
        $script:cpuY += 0.85
    }
    elseif ($target -lt $script:cpuY - 0.4) {
        $script:cpuY -= 0.85
    }
    $script:cpuY = [Math]::Max(1, [Math]::Min($script:height - $script:paddleHeight - 1, $script:cpuY))
}

function Update-Ball {
    $script:ballX += $script:ballDx
    $script:ballY += $script:ballDy

    if ($script:ballY -le 1) {
        $script:ballY = 1
        $script:ballDy *= -1
    }
    elseif ($script:ballY -ge $script:height - 2) {
        $script:ballY = $script:height - 2
        $script:ballDy *= -1
    }

    $playerHit = $script:ballX -le 3 -and $script:ballY -ge $script:playerY -and $script:ballY -le ($script:playerY + $script:paddleHeight)
    $cpuHit = $script:ballX -ge ($script:width - 4) -and $script:ballY -ge $script:cpuY -and $script:ballY -le ($script:cpuY + $script:paddleHeight)

    if ($playerHit) {
        $script:ballX = 4
        Bounce-FromPaddle -PaddleY $script:playerY -Direction 1
    }
    elseif ($cpuHit) {
        $script:ballX = $script:width - 5
        Bounce-FromPaddle -PaddleY $script:cpuY -Direction -1
    }

    if ($script:ballX -lt 0) {
        $script:cpuScore++
        $script:message = "CPU scored"
        Reset-Ball -Direction 1
    }
    elseif ($script:ballX -ge $script:width) {
        $script:playerScore++
        $script:message = "You scored"
        Reset-Ball -Direction -1
    }

    if ($script:playerScore -ge $script:winScore -or $script:cpuScore -ge $script:winScore) {
        $script:message = if ($script:playerScore -gt $script:cpuScore) {
            "You win! Press R to play again or Q to quit"
        }
        else {
            "CPU wins! Press R to play again or Q to quit"
        }
        $script:paused = $true
    }
}

function Set-Text {
    param(
        [char[][]]$Grid,
        [int]$Row,
        [string]$Text
    )

    $start = [Math]::Max(1, [int]($script:width / 2 - $Text.Length / 2))
    for ($i = 0; $i -lt $Text.Length -and ($start + $i) -lt ($script:width - 1); $i++) {
        $Grid[$Row][$start + $i] = $Text[$i]
    }
}

function Draw-Game {
    $grid = New-Object 'char[][]' $script:height
    for ($y = 0; $y -lt $script:height; $y++) {
        $grid[$y] = New-Object 'char[]' $script:width
        for ($x = 0; $x -lt $script:width; $x++) {
            $grid[$y][$x] = ' '
        }
    }

    for ($x = 0; $x -lt $script:width; $x++) {
        $grid[0][$x] = '-'
        $grid[$script:height - 1][$x] = '-'
    }
    for ($y = 0; $y -lt $script:height; $y++) {
        $grid[$y][0] = '|'
        $grid[$y][$script:width - 1] = '|'
    }
    for ($y = 2; $y -lt $script:height - 2; $y += 2) {
        $grid[$y][[int]($script:width / 2)] = ':'
    }

    for ($i = 0; $i -lt $script:paddleHeight; $i++) {
        $grid[[int]$script:playerY + $i][2] = '#'
        $grid[[int]$script:cpuY + $i][$script:width - 3] = '#'
    }

    $bx = [int][Math]::Round($script:ballX)
    $by = [int][Math]::Round($script:ballY)
    if ($bx -ge 0 -and $bx -lt $script:width -and $by -ge 0 -and $by -lt $script:height) {
        $grid[$by][$bx] = 'O'
    }

    Set-Text -Grid $grid -Row 0 -Text " Terminal Pong   You $script:playerScore : $script:cpuScore CPU "
    Set-Text -Grid $grid -Row ($script:height - 1) -Text " $script:message "

    $lines = for ($y = 0; $y -lt $script:height; $y++) {
        -join $grid[$y]
    }
    [Console]::SetCursorPosition(0, 0)
    [Console]::Write(($lines -join "`n"))
}

Reset-Ball -Direction @(-1, 1)[(Get-Random -Minimum 0 -Maximum 2)]

$oldCursorVisible = [Console]::CursorVisible
[Console]::CursorVisible = $false
Clear-Host

try {
    while ($running) {
        $started = Get-Date
        Handle-Input
        if (-not $paused) {
            Update-Cpu
            Update-Ball
        }
        Draw-Game

        $elapsed = ((Get-Date) - $started).TotalMilliseconds
        $sleep = [Math]::Max(1, $frameMs - $elapsed)
        Start-Sleep -Milliseconds $sleep
    }
}
finally {
    [Console]::CursorVisible = $oldCursorVisible
    Clear-Host
    Write-Host "Thanks for playing Terminal Pong."
}
