@echo off
title Initialize Worxpertise AI Mail Assistant PostgreSQL Database
setlocal enabledelayedexpansion
echo ========================================================
echo   Setting up PostgreSQL database: worxpertise_mail_db
echo ========================================================
echo.

set PSQL_PATH="C:\Program Files\PostgreSQL\18\bin\psql.exe"
if not exist %PSQL_PATH% (
    echo [ERROR] psql.exe not found at %PSQL_PATH%
    echo Install PostgreSQL 18 or adjust PSQL_PATH in this script.
    pause
    exit /b 1
)

echo Checking if database worxpertise_mail_db exists...
%PSQL_PATH% -U postgres -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='worxpertise_mail_db'" | findstr /c:"1" >nul
if !errorlevel! neq 0 (
    echo Creating database worxpertise_mail_db...
    %PSQL_PATH% -U postgres -d postgres -c "CREATE DATABASE worxpertise_mail_db;"
    if !errorlevel! neq 0 (
        echo [ERROR] Could not create database worxpertise_mail_db.
        pause
        exit /b 1
    )
) else (
    echo [INFO] Database worxpertise_mail_db already exists.
)

echo.
echo Applying schema migration: 001_initial_schema.sql ...
%PSQL_PATH% -U postgres -d worxpertise_mail_db -f "%~dp0migrations\001_initial_schema.sql"
if !errorlevel! neq 0 (
    echo [WARNING] Schema migration reported an error. Check PostgreSQL password/logs.
    pause
    exit /b 1
)

echo.
echo ========================================================
echo   Success! Database worxpertise_mail_db is ready.
echo ========================================================
echo.
pause
