"""
Setup script for the reorganized F.A.R.F.A.N system
"""

from setuptools import setup, find_packages

# Read requirements from requirements.txt
def read_requirements():
    try:
        with open('requirements.txt', 'r') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    except FileNotFoundError:
        return []

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="farfan",
    version="1.2.0",
    author="PDT Processing Team",
    author_email="team@farfan.com",
    description="F.A.R.F.A.N - Technical Document Processing System",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    include_package_data=True,
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
    python_requires=">=3.8",
    install_requires=read_requirements(),
    extras_require={
        "client": [
            "requests>=2.31.0",
            "httpx>=0.25.0",
            "pydantic>=2.5.0",
            "typing-extensions>=4.8.0"
        ],
        "dev": [
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.0.0",
            "httpx>=0.25.0"
        ],
        "full": [
            "requests>=2.31.0",
            "httpx>=0.25.0",
            "pydantic>=2.5.0",
            "typing-extensions>=4.8.0",
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
            "black>=23.0.0",
            "flake8>=6.0.0"
        ]
    },
    entry_points={
        "console_scripts": [
            "farfan=main_new:run_server",
        ],
    },
    package_data={
        "farfan": ["**/*.yaml", "**/*.yml", "**/*.json"],
        "config_consolidated": ["*.yaml", "*.yml", "*.json"],
    }
)