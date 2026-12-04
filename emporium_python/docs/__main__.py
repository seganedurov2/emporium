"""CLI entry point for docs module."""

from docs import (
    list_docs,
    read_doc,
    search_docs,
    get_changelog,
    get_python_port_plan,
    get_latest_release_plan,
)


def main():
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python -m docs <command> [args]")
        print("Commands:")
        print("  list              - List all documentation files")
        print("  read <name>       - Read a specific doc file")
        print("  search <query>    - Search all docs for query")
        print("  changelog         - Show CHANGELOG.md")
        print("  plan              - Show PLAN_PYTHON_PORT.md")
        print("  latest            - Show latest RELEASE_PLAN")
        sys.exit(1)
    
    cmd = sys.argv[1]
    
    if cmd == "list":
        for name in list_docs():
            print(name)
    
    elif cmd == "read":
        if len(sys.argv) < 3:
            print("Usage: python -m docs read <filename>")
            sys.exit(1)
        content = read_doc(sys.argv[2])
        if content:
            print(content)
        else:
            print(f"File not found: {sys.argv[2]}")
            sys.exit(1)
    
    elif cmd == "search":
        if len(sys.argv) < 3:
            print("Usage: python -m docs search <query>")
            sys.exit(1)
        results = search_docs(sys.argv[2])
        for r in results:
            print(f"\n=== {r['file']} ===")
            for m in r['matches']:
                print(m)
    
    elif cmd == "changelog":
        print(get_changelog())
    
    elif cmd == "plan":
        print(get_python_port_plan())
    
    elif cmd == "latest":
        print(get_latest_release_plan())
    
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()