# CodeGuardian – AI-Assisted Code Quality Auditor

**CodeGuardian** is a production-grade, AI-powered code quality auditing platform that analyzes source code repositories, detects complexity and architectural issues, and generates actionable refactoring recommendations using LLM technology. The system models inter-service dependencies as a graph using Neo4j and exposes REST APIs via Flask.

## 🎯 Key Features

- **Comprehensive Code Analysis**: Detects complexity, architectural, and maintainability issues
- **AI-Powered Recommendations**: Generates actionable refactoring suggestions using LLM abstraction
- **Dependency Graph Modeling**: Models code dependencies using Neo4j graph database
- **RESTful API**: Clean Flask-based API for integration
- **Scalable Architecture**: Designed for production use with clean separation of concerns
- **Multi-Repository Support**: Analyzes local paths or GitHub repositories

## 🏗️ Architecture

### System Components

```
CodeGuardian/
├── api/                    # Flask REST API layer
├── services/               # Business logic services
├── analyzers/              # Code analysis engines
│   ├── complexity.py      # Cyclomatic complexity analysis
│   ├── architecture.py    # Architectural pattern detection
│   └── maintainability.py  # Code maintainability checks
├── ai/                     # AI recommendation engine
│   ├── llm_provider.py    # LLM provider abstraction
│   └── recommendation_engine.py
├── graph/                  # Neo4j graph modeling
│   ├── neo4j_client.py    # Neo4j database client
│   └── dependency_builder.py
├── models/                 # Data models
├── utils/                  # Utility functions
└── config/                 # Configuration management
```

### Design Principles

- **Clean Architecture**: Strict separation of concerns with dependency injection
- **Pluggable Analyzers**: Extensible analyzer pipeline
- **Provider Abstraction**: LLM providers are swappable (OpenAI, Mock, etc.)
- **Type Safety**: Full type hints throughout
- **Production Ready**: Structured logging, error handling, configuration management

## 📋 Requirements

- Python 3.11+
- Neo4j 5.x (for dependency graph features)
- OpenAI API key (optional, for AI recommendations)

## 🚀 Quick Start

### 1. Installation

```bash
# Clone or navigate to the project
cd Project3

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file (or copy from `.env.example`):

```bash
# Flask Configuration
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_DEBUG=false

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# LLM Provider (use "mock" for testing, "openai" for production)
LLM_PROVIDER=mock
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-3.5-turbo
```

### 3. Start Neo4j (Optional)

If using dependency graph features:

```bash
# Using Docker
docker run -d \
  --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:latest
```

### 4. Run the Application

```bash
python app.py
```

The API will be available at `http://localhost:5000`

## 📡 API Documentation

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "CodeGuardian",
  "version": "1.0.0"
}
```

### Analyze Repository

```http
POST /analyze/repo
Content-Type: application/json

{
  "repo_path": "/path/to/repository",
  "exclude_dirs": ["venv", ".git"]  // optional
}
```

**Response:**
```json
{
  "analysis": {
    "repository_path": "/path/to/repository",
    "timestamp": "2024-01-15T10:30:00",
    "total_files_analyzed": 42,
    "total_issues": 156,
    "modules": [...],
    "issues": [...],
    "summary": {
      "total_lines": 15000,
      "total_functions": 320,
      "average_complexity": 8.5,
      "issues_by_category": {...},
      "issues_by_severity": {...}
    }
  },
  "recommendations": [
    {
      "id": "rec-123",
      "issue_id": "issue-456",
      "title": "Reduce Cyclomatic Complexity",
      "description": "...",
      "impact": ["readability", "maintainability"],
      "priority": 8,
      "refactoring_suggestions": [...],
      "estimated_benefit": "...",
      "risk_level": "low"
    }
  ],
  "dependency_graph": {
    "nodes": [...],
    "edges": [...],
    "statistics": {...}
  }
}
```

### Get Dependency Graph

```http
GET /graph/dependencies?top_coupled=10&detect_cycles=true
```

**Response:**
```json
{
  "summary": {
    "total_nodes": 450,
    "total_edges": 1200,
    "node_types": {
      "module": 150,
      "class": 200,
      "function": 100
    }
  },
  "top_coupled_modules": [...],
  "high_impact_nodes": [...],
  "circular_dependencies": [...],
  "circular_dependency_count": 3
}
```

### Clear Graph

```http
POST /graph/clear
```

## 🔍 Code Analysis Features

### Complexity Analysis
- Cyclomatic complexity detection
- Function length analysis
- Nesting depth detection
- Cognitive complexity metrics

### Architecture Analysis
- God class detection
- Tight coupling identification
- Deep inheritance detection
- Large module detection

### Maintainability Analysis
- Missing docstring detection
- Type hint coverage
- Dead code detection
- Magic number identification

## 🤖 AI Recommendations

The system uses LLM providers to generate contextual refactoring recommendations:

- **Issue-Specific**: Recommendations tied to specific code issues
- **Actionable**: Includes before/after code examples
- **Prioritized**: Priority scoring (1-10)
- **Impact-Aware**: Categorizes impact (performance, readability, scalability, etc.)
- **Risk-Assessed**: Provides risk level for refactoring

### Supported LLM Providers

- **OpenAI**: GPT-3.5-turbo, GPT-4, etc.
- **Mock**: For testing and development (no API key required)

## 📊 Dependency Graph

Neo4j stores:
- **Nodes**: Modules, Classes, Functions, Services
- **Relationships**: IMPORTS, CALLS, DEPENDS_ON, INHERITS

Query capabilities:
- Top coupled modules
- Circular dependency detection
- High-impact node identification
- Dependency path analysis

## 🧪 Testing

Run the test suite:

```bash
pytest
```

With coverage:

```bash
pytest --cov=. --cov-report=html
```

## 📁 Project Structure

```
Project3/
├── api/                    # Flask API routes
├── services/               # Business logic
│   ├── code_analyzer_service.py
│   └── metrics_collector.py
├── analyzers/              # Analysis engines
│   ├── base.py
│   ├── complexity.py
│   ├── architecture.py
│   └── maintainability.py
├── ai/                     # AI layer
│   ├── llm_provider.py
│   └── recommendation_engine.py
├── graph/                  # Graph database
│   ├── neo4j_client.py
│   └── dependency_builder.py
├── models/                 # Data models
│   ├── analysis.py
│   ├── recommendation.py
│   └── dependency.py
├── utils/                  # Utilities
│   ├── logger.py
│   ├── file_utils.py
│   └── github_utils.py
├── config/                 # Configuration
│   └── settings.py
├── tests/                  # Test suite
├── app.py                  # Application entry point
├── requirements.txt
└── README.md
```

## 🎓 Resume Impact Summary

**CodeGuardian** demonstrates:

- **Backend Engineering**: Production-grade Flask REST API with clean architecture
- **AI Integration**: LLM abstraction layer for scalable AI recommendations
- **Graph Databases**: Neo4j integration for dependency modeling
- **Code Analysis**: AST-based static analysis with multiple analyzers
- **System Design**: Scalable, testable, maintainable architecture
- **Full-Stack Skills**: End-to-end system from analysis to recommendations

**Technologies**: Python, Flask, Neo4j, OpenAI API, AST parsing, pytest

**Key Metrics**:
- Analyzes 100+ files per repository
- Generates 100+ AI recommendations per analysis
- Models complex dependency graphs
- Production-ready error handling and logging

## 🔧 Configuration

All configuration is environment-based:

- `FLASK_HOST`, `FLASK_PORT`: Flask server configuration
- `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`: Neo4j connection
- `LLM_PROVIDER`: "openai" or "mock"
- `OPENAI_API_KEY`, `OPENAI_MODEL`: OpenAI configuration
- `LOG_LEVEL`, `LOG_FILE`: Logging configuration

## 📝 Example Usage

### Analyze Local Repository

```bash
curl -X POST http://localhost:5000/analyze/repo \
  -H "Content-Type: application/json" \
  -d '{"repo_path": "/path/to/my/project"}'
```

### Analyze GitHub Repository

```bash
curl -X POST http://localhost:5000/analyze/repo \
  -H "Content-Type: application/json" \
  -d '{"repo_path": "https://github.com/user/repo"}'
```

### Get Dependency Graph

```bash
curl http://localhost:5000/graph/dependencies?top_coupled=10
```

## 🚧 Future Enhancements

- Support for multiple languages (JavaScript, Java, etc.)
- Real-time analysis via WebSocket
- Integration with CI/CD pipelines
- Custom rule configuration
- Team collaboration features
- Historical trend analysis

## 📄 License

This project is designed for portfolio and educational purposes.

## 🤝 Contributing

This is a portfolio project demonstrating production engineering skills.

---

**Built with ❤️ for demonstrating production-grade backend engineering skills**

