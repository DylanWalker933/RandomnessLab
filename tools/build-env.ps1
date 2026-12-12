$toolsDir = 'E:\BigCreate\artifacts\v2-tools'
if (Test-Path "$toolsDir\cargo\bin\cargo.exe") {
    $env:CARGO_HOME = "$toolsDir\cargo"
    $env:RUSTUP_HOME = "$toolsDir\rustup"
    $env:Path = "$toolsDir\cargo\bin;" + $env:Path
}
$env:CARGO_HTTP_MULTIPLEXING = 'false'
