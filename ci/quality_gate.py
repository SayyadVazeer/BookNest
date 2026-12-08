"""Evaluate Trivy reports and fail when the scanned app images have findings."""

import json
import os
import sys
from pathlib import Path

GATED_SERVICES = ("auth", "book", "borrow", "frontend")
ADVISORY_SERVICES = ("db",)


def wanted_severities():
    raw = os.getenv("GATE_SEVERITY", "HIGH,CRITICAL")
    return {part.strip().upper() for part in raw.split(",") if part.strip()}


def load_report(path):
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"  could not read {path.name}: {exc}")
        return None


def matching_findings(report, severities):
    seen = set()
    found = []
    for result in report.get("Results") or []:
        target = result.get("Target", "")
        for vuln in result.get("Vulnerabilities") or []:
            if (vuln.get("Severity") or "").upper() not in severities:
                continue
            key = (
                target,
                vuln.get("VulnerabilityID"),
                vuln.get("PkgName"),
                vuln.get("InstalledVersion"),
            )
            if key in seen:
                continue
            seen.add(key)
            found.append(vuln)
    return found


def summarise(services, reports_dir, severities):
    rows = []
    for service in services:
        path = reports_dir / f"trivy-{service}.json"
        if not path.exists():
            rows.append((service, "missing report", 1))
            continue
        report = load_report(path)
        if report is None:
            rows.append((service, "unreadable report", 1))
            continue
        findings = matching_findings(report, severities)
        critical = sum(1 for v in findings if (v.get("Severity") or "").upper() == "CRITICAL")
        high = sum(1 for v in findings if (v.get("Severity") or "").upper() == "HIGH")
        rows.append((service, f"{high} HIGH / {critical} CRITICAL", len(findings)))
    return rows


def main():
    reports_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
    severities = wanted_severities()

    print(f"Quality gate severities: {', '.join(sorted(severities))}")
    print(f"{'service':<10}{'findings':<24}{'blocking'}")
    print("-" * 46)

    blocking = 0
    for service, label, count in summarise(GATED_SERVICES, reports_dir, severities):
        blocking += count
        print(f"{service:<10}{label:<24}{count}")

    for service, label, count in summarise(ADVISORY_SERVICES, reports_dir, severities):
        print(f"{service:<10}{label:<24}{count} (advisory)")

    if blocking:
        print(f"\nGate failed: {blocking} blocking issue(s) in the application images.")
        print("Rebuild on a newer base image or fix the dependency, then run again.")
        return 1

    print("\nGate passed: no blocking findings in the application images.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
