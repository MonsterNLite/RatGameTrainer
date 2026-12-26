# SPDX-License-Identifier: GPL-3.0-only
param([string]$Managed = (Join-Path $PSScriptRoot '../Rat Game_Data/Managed'))
$ErrorActionPreference = 'Stop'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
$references = 'mscorlib','System','System.Core','netstandard','UnityEngine','UnityEngine.CoreModule','UnityEngine.IMGUIModule','UnityEngine.TextRenderingModule','UnityEngine.PhysicsModule','Unity.Netcode.Runtime','Unity.Collections','Assembly-CSharp'
$arguments = foreach ($lib in $references) {
    $path = (Resolve-Path -LiteralPath (Join-Path $Managed "$lib.dll")).Path
    "/reference:$path"
}
& $compiler /nologo /codepage:65001 /noconfig /nostdlib /target:library /optimize+ @arguments "/out:$PSScriptRoot\src\RatExplore25.dll" "$PSScriptRoot\src\Explore.cs" "$PSScriptRoot\src\Workshop.cs" "$PSScriptRoot\src\Scout.cs" "$PSScriptRoot\src\Sudoku.cs"
if ($LASTEXITCODE -ne 0) { throw 'Explore build failed' }
