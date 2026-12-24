@echo off
setlocal enabledelayedexpansion
rem Compila el helper BC6H (vendor/bc6h_enc/harness.cpp, MIT) con MSVC.
rem Salida: build\bc6h_enc\harness.exe. Reproducible (/Brepro): la misma
rem fuente + toolset da el mismo binario; el kit lo verifica por conocido-vector
rem (pokopia/textures_bc6h.verificar_conocido_vector), no por sha256.
rem No depende de vcvars64.bat (en algunas instalaciones falla): localiza MSVC
rem con vswhere y monta INCLUDE/LIB/PATH a mano. Overrides opcionales:
rem   PKP_VC_DIR   = carpeta VC\Tools\MSVC\<version>
rem   PKP_WIN_SDK  = carpeta Windows Kits\10
rem Sin bloques ( ... ) alrededor de rutas con parentesis: se usan etiquetas.

set "RAIZ=%~dp0..\.."
for %%i in ("%RAIZ%") do set "RAIZ=%%~fi"
set "OUT=%RAIZ%\build\bc6h_enc"
set "FUENTE=%RAIZ%\vendor\bc6h_enc\harness.cpp"
set "PF86=%ProgramFiles(x86)%"

if not exist "%FUENTE%" goto sin_fuente

set "VC=%PKP_VC_DIR%"
if defined VC goto tengo_vc
set "VSW=%PF86%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSW%" goto sin_vswhere
set "VS="
for /f "usebackq tokens=*" %%i in (`"%VSW%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%i"
if not defined VS goto sin_msvc
for /d %%d in ("%VS%\VC\Tools\MSVC\*") do set "VC=%%d"
:tengo_vc
if not exist "%VC%\bin\Hostx64\x64\cl.exe" goto sin_cl

set "SDK=%PKP_WIN_SDK%"
if not defined SDK set "SDK=%PF86%\Windows Kits\10"
set "SDKV="
for /d %%d in ("%SDK%\Include\10.*") do set "SDKV=%%~nxd"
if not defined SDKV goto sin_sdk

set "INCLUDE=%VC%\include;%SDK%\Include\%SDKV%\ucrt;%SDK%\Include\%SDKV%\shared;%SDK%\Include\%SDKV%\um"
set "LIB=%VC%\lib\x64;%SDK%\Lib\%SDKV%\ucrt\x64;%SDK%\Lib\%SDKV%\um\x64"
set "PATH=%VC%\bin\Hostx64\x64;%PATH%"

if not exist "%OUT%" mkdir "%OUT%"
"%VC%\bin\Hostx64\x64\cl.exe" /nologo /O2 /std:c++17 /EHsc /Brepro /Fo:"%OUT%\harness.obj" /Fe:"%OUT%\harness.exe" "%FUENTE%"
if errorlevel 1 goto fallo_cl
echo helper BC6H compilado: %OUT%\harness.exe
exit /b 0

:sin_fuente
echo ERROR: no existe %FUENTE%
exit /b 1
:sin_vswhere
echo ERROR: no se encontro vswhere.exe; define PKP_VC_DIR
exit /b 1
:sin_msvc
echo ERROR: vswhere no encontro MSVC; define PKP_VC_DIR
exit /b 1
:sin_cl
echo ERROR: no hay cl.exe en %VC%\bin\Hostx64\x64
exit /b 1
:sin_sdk
echo ERROR: no hay Include\10.* en %SDK%; define PKP_WIN_SDK
exit /b 1
:fallo_cl
echo ERROR: cl.exe fallo
exit /b 1
