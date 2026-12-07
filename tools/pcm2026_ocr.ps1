# PCM26 赛事 HUD OCR 工作进程（常驻，低占用）
# 每 0.8 秒截取左下角车手面板区域，用 Windows 自带 OCR 识别坡度等数字，
# 结果写入 build/hud_ocr.json 供悬浮窗读取。
param(
    [int]$X = 0,
    [int]$Y = 700,
    [int]$W = 340,
    [int]$H = 220,
    [int]$IntervalMs = 800,
    [int]$Scale = 1,
    [switch]$Once
)

Add-Type -AssemblyName System.Runtime.WindowsRuntime
Add-Type -AssemblyName System.Drawing
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Foundation, ContentType=WindowsRuntime]

$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]

function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { Write-Error "OCR engine unavailable"; exit 1 }

$outPath = Join-Path $PSScriptRoot "..\build\hud_ocr.json"
$outFull = [System.IO.Path]::GetFullPath($outPath)

while ($true) {
    try {
        $src = New-Object System.Drawing.Bitmap($W, $H)
        $sg = [System.Drawing.Graphics]::FromImage($src)
        $sg.CopyFromScreen($X, $Y, 0, 0, (New-Object System.Drawing.Size($W, $H)))
        $sg.Dispose()
        if ($Scale -gt 1) {
            $bmp = New-Object System.Drawing.Bitmap(($W * $Scale), ($H * $Scale))
            $g = [System.Drawing.Graphics]::FromImage($bmp)
            $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $g.DrawImage($src, 0, 0, ($W * $Scale), ($H * $Scale))
            $g.Dispose()
            $src.Dispose()
        } else {
            $bmp = $src
        }
        $ms = New-Object System.IO.MemoryStream
        $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose()
        $bytes = $ms.ToArray()
        $ms.Dispose()

        $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
        $writer = New-Object Windows.Storage.Streams.DataWriter($stream)
        $writer.WriteBytes($bytes)
        $null = Await ($writer.StoreAsync()) ([uint32])
        $writer.DetachStream() | Out-Null
        $stream.Seek(0)

        $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $softwareBitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $result = Await ($engine.RecognizeAsync($softwareBitmap)) ([Windows.Media.Ocr.OcrResult])
        $text = $result.Text

        $obj = [ordered]@{
            ts    = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
            text  = $text
            lines = @($result.Lines | ForEach-Object { $_.Text })
        }
        $json = $obj | ConvertTo-Json -Compress
        $tmp = "$outFull.tmp"
        [System.IO.File]::WriteAllText($tmp, $json, [System.Text.Encoding]::UTF8)
        Move-Item -Force $tmp $outFull
        if ($Once) { break }
    } catch {
        try {
            $err = [ordered]@{ ts = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds(); text = ""; error = "$_" }
            [System.IO.File]::WriteAllText("$outFull.tmp", ($err | ConvertTo-Json -Compress), [System.Text.Encoding]::UTF8)
            Move-Item -Force "$outFull.tmp" $outFull
        } catch {}
    }
    Start-Sleep -Milliseconds $IntervalMs
}
