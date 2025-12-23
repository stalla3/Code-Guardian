"""Example usage of CodeGuardian API."""

import requests
import json

# API base URL
BASE_URL = "http://localhost:5000"


def analyze_repository_example():
    """Example: Analyze a local repository."""
    url = f"{BASE_URL}/analyze/repo"
    payload = {
        "repo_path": "/path/to/your/repository",
        "exclude_dirs": ["venv", ".git", "__pycache__"]
    }

    print("Analyzing repository...")
    response = requests.post(url, json=payload)

    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Analysis Complete!")
        print(f"Files analyzed: {data['analysis']['total_files_analyzed']}")
        print(f"Issues found: {data['analysis']['total_issues']}")
        print(f"Recommendations: {len(data['recommendations'])}")
        print(f"\nTop Issues by Category:")
        for category, count in data['analysis']['summary']['issues_by_category'].items():
            print(f"  - {category}: {count}")
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.json())


def analyze_github_repo_example():
    """Example: Analyze a GitHub repository."""
    url = f"{BASE_URL}/analyze/repo"
    payload = {
        "repo_path": "https://github.com/user/repo"
    }

    print("Cloning and analyzing GitHub repository...")
    response = requests.post(url, json=payload)

    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Analysis Complete!")
        print(f"Files analyzed: {data['analysis']['total_files_analyzed']}")
        print(f"Recommendations: {len(data['recommendations'])}")
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.json())


def get_dependency_graph_example():
    """Example: Get dependency graph information."""
    url = f"{BASE_URL}/graph/dependencies"
    params = {
        "top_coupled": 10,
        "detect_cycles": "true"
    }

    print("Fetching dependency graph...")
    response = requests.get(url, params=params)

    if response.status_code == 200:
        data = response.json()
        print(f"\n✅ Graph Summary:")
        print(f"Total nodes: {data['summary']['total_nodes']}")
        print(f"Total edges: {data['summary']['total_edges']}")
        print(f"\nTop Coupled Modules:")
        for module in data['top_coupled_modules'][:5]:
            print(f"  - {module['name']}: {module['dependency_count']} dependencies")
        if data.get('circular_dependencies'):
            print(f"\n⚠️  Found {data['circular_dependency_count']} circular dependencies")
    else:
        print(f"❌ Error: {response.status_code}")
        print(response.json())


def health_check_example():
    """Example: Health check."""
    url = f"{BASE_URL}/health"
    response = requests.get(url)

    if response.status_code == 200:
        data = response.json()
        print(f"✅ Service Status: {data['status']}")
        print(f"Version: {data['version']}")
    else:
        print(f"❌ Service Unavailable")


if __name__ == "__main__":
    print("CodeGuardian API Examples\n" + "=" * 50)

    # Health check
    print("\n1. Health Check")
    print("-" * 30)
    health_check_example()

    # Uncomment to run other examples:
    # print("\n2. Analyze Local Repository")
    # print("-" * 30)
    # analyze_repository_example()

    # print("\n3. Analyze GitHub Repository")
    # print("-" * 30)
    # analyze_github_repo_example()

    # print("\n4. Get Dependency Graph")
    # print("-" * 30)
    # get_dependency_graph_example()

