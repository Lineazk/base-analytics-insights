# Contributing to Base Analytics Insights

We welcome contributions to Base Analytics Insights! This document provides guidelines for contributing to the project.

## Table of Contents

- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Code Style](#code-style)
- [Testing](#testing)
- [Documentation](#documentation)
- [Pull Request Process](#pull-request-process)
- [Reporting Issues](#reporting-issues)

## Getting Started

1. **Fork the repository** on GitHub
2. **Clone your fork** locally:
   ```bash
   git clone https://github.com/your-username/base-analytics-insights.git
   cd base-analytics-insights
   ```
3. **Set up your development environment** (see below)
4. **Create a new branch** for your feature:
   ```bash
   git checkout -b feature/your-feature-name
   ```

## Development Setup

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Git

### Environment Setup

1. **Create a virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

4. **Initialize the database**:
   ```bash
   python scripts/collect_metrics.py
   ```

## Code Style

We follow Python's PEP 8 style guide with some additional guidelines:

### Python Code

- Use 4 spaces for indentation
- Limit lines to 88 characters
- Use meaningful variable and function names
- Include docstrings for all public functions and classes
- Type hints are encouraged for better code clarity

### Example

```python
def calculate_growth_rate(current_value: float, previous_value: float) -> float:
    """
    Calculate the growth rate between two values.
    
    Args:
        current_value: Current period value
        previous_value: Previous period value
    
    Returns:
        Growth rate as percentage
    """
    if previous_value == 0:
        return 0.0
    return ((current_value - previous_value) / previous_value) * 100
```

### Documentation

- Write clear, concise comments
- Document complex algorithms
- Include examples in docstrings
- Keep README files updated

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=scripts

# Run specific test file
pytest tests/test_metrics.py
```

### Writing Tests

- Test functions should start with `test_`
- Use descriptive test names
- Include both positive and negative test cases
- Mock external APIs when necessary

### Example Test

```python
import pytest
from scripts.collect_metrics import BaseMetricsCollector

def test_calculate_growth_rate():
    collector = BaseMetricsCollector()
    
    # Test normal case
    assert collector.calculate_growth_rate(110, 100) == 10.0
    
    # Test zero previous value
    assert collector.calculate_growth_rate(100, 0) == 0.0
```

## Documentation

### API Documentation

We use docstrings following Google's style:

```python
def analyze_correlation(data: pd.DataFrame, threshold: float = 0.3) -> Dict[str, Any]:
    """
    Analyze correlations between metrics in the dataset.
    
    Args:
        data: DataFrame containing metrics data
        threshold: Minimum correlation threshold for significance
        
    Returns:
        Dictionary containing correlation analysis results
        
    Raises:
        ValueError: If data is empty or contains no numeric columns
    """
    # Implementation
```

### README Updates

- Update README.md when adding new features
- Include installation instructions for new dependencies
- Add examples for new functionality

## Pull Request Process

### Development Workflow

1. **Create a feature branch** from `main`
2. **Make your changes** following the guidelines above
3. **Write tests** for new functionality
4. **Update documentation** as needed
5. **Test your changes** thoroughly
6. **Commit your changes** with clear commit messages
7. **Push to your fork** and create a pull request

### Commit Message Format

```
type(scope): description

[optional body]

[optional footer]
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code formatting
- `refactor`: Code refactoring
- `test`: Test-related changes
- `chore`: Build or tooling changes

Examples:
```
feat(metrics): add daily active addresses tracking
fix(analyzer): correct growth rate calculation for zero values
docs(readme): update installation instructions
```

### Pull Request Guidelines

1. **Title should be clear and descriptive**
2. **Include a detailed description** of changes
3. **Reference related issues** with `#123`
4. **Ensure all tests pass**
5. **Update documentation** if needed
6. **Link to related discussions** if applicable

## Reporting Issues

### Bug Reports

When reporting bugs, please include:

1. **Environment details**:
   - Python version
   - Package versions
   - Operating system

2. **Steps to reproduce**:
   - Clear, step-by-step instructions
   - Sample data if applicable
   - Expected vs actual behavior

3. **Error messages**:
   - Full traceback if available
   - Screenshots if helpful

### Feature Requests

For feature requests, include:

1. **Problem statement**: What problem does this solve?
2. **Proposed solution**: How should it work?
3. **Use cases**: Who will use this and how?
4. **Alternatives considered**: Any other approaches you've thought of?

### Security Issues

Please report security vulnerabilities privately to:
- GitHub Security: https://github.com/Souravjoy7/base-analytics-insights/security/advisories
- Email: [security contact]

## Community Guidelines

### Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help newcomers learn
- Follow the project's mission

### Communication

- Use GitHub issues for bug reports and feature requests
- Join discussions in existing issues and PRs
- Be patient with response times
- Provide context when asking questions

### Recognition

- Contributors will be recognized in the project's README
- Major contributors may be added as maintainers
- We appreciate all contributions, big or small

## License

By contributing to Base Analytics Insights, you agree that your contributions will be licensed under the MIT License.

Thank you for your contributions! 🎉