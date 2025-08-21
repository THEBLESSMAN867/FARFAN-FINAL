# REPO CONTEXT
This file contains important context about this repo for [Tonkotsu](https://www.tonkotsu.ai) and helps it work faster and generate better code.

## Repository Status
This repository contains a technical document ingestion engine for processing PDT (Planes de Desarrollo Territorial) files with structured text extraction and semantic sectioning capabilities.

## Commands
Since this is a Python-based ingestion engine, use the following commands:

1. **Initial setup**: 
   ```bash
   pip install -r requirements.txt
   python -m spacy download es_core_news_sm
   ```
   
2. **Build**: No specific build process, runs directly with Python
   
3. **Lint**: 
   ```bash
   flake8 --max-line-length=100 ingestion_engine/ main.py
   black --check ingestion_engine/ main.py
   ```
   
4. **Tests**: 
   ```bash
   pytest -m "not slow"  # Quick tests
   pytest                # Full test suite
   ```
   
5. **Dev server**: 
   ```bash
   python main.py
   # or with Docker
   docker-compose up
   ```
