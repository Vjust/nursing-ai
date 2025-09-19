#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${YELLOW}Running Backend Tests...${NC}"

# Check if virtual environment is activated
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo -e "${RED}Virtual environment not activated. Please activate it first.${NC}"
    exit 1
fi

# Install test dependencies if not already installed
echo -e "${YELLOW}Installing test dependencies...${NC}"
pip install -r requirements.txt

# Run tests with coverage
echo -e "${YELLOW}Running tests with coverage...${NC}"
pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html

# Check if tests passed
if [ $? -eq 0 ]; then
    echo -e "${GREEN}All tests passed! 🎉${NC}"
    echo -e "${GREEN}Coverage report generated in htmlcov/index.html${NC}"
else
    echo -e "${RED}Some tests failed! ❌${NC}"
    exit 1
fi
