"""Check installed mysql-connector-python version and recommend upgrade.

Usage:
    python check_mysql_connector.py

This script prints the installed version and suggests `pip` commands if upgrade
is recommended.
"""
import sys

MIN_REQUIRED = (8, 0, 33)


def parse_version(vstr):
    parts = []
    for p in vstr.split('.'):
        num = ''
        for ch in p:
            if ch.isdigit():
                num += ch
            else:
                break
        if num:
            parts.append(int(num))
        else:
            parts.append(0)
    # pad to length 3
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


def main():
    try:
        import mysql.connector as mc
    except Exception as e:
        print("mysql.connector is not installed or failed to import:", e)
        print("Install with: pip install mysql-connector-python")
        sys.exit(1)

    vstr = getattr(mc, '__version__', None) or getattr(mc, 'version', None) or '0.0.0'
    try:
        ver = parse_version(vstr)
    except Exception:
        ver = (0, 0, 0)

    print(f"mysql-connector-python version: {vstr}")

    if ver < MIN_REQUIRED:
        print("\nRecommendation: your connector is older than the recommended minimum.")
        print("Upgrade with:")
        print("  pip install --upgrade mysql-connector-python")
    else:
        print("\nYour mysql-connector-python version should support caching_sha2_password authentication.")


if __name__ == '__main__':
    main()
