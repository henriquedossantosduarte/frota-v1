@echo off
title Sistema de Controle de Frota
echo Iniciando o sistema...
call .venv\Scripts\activate
:: O comando abaixo cria o banco de dados automaticamente se não existir
flask db upgrade
echo Servidor rodando em http://127.0.0.1:5000
python run.py
pause