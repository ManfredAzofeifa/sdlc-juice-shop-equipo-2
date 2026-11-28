"""Arma el esqueleto de seguridad/fase-5/.trivyignore.yaml a partir del reporte JSON de Trivy.

Uso: python3 seguridad/fase-5/esqueleto_linea_base.py trivy-reporte.json > borrador.yaml
Cada statement queda vacío a propósito: el equipo escribe la justificación y cita el issue de hallazgo.
"""
import json
import sys
from datetime import date, timedelta

VENCE = (date.today() + timedelta(days=90)).isoformat()


def main(ruta):
    with open(ruta, encoding="utf-8") as f:
        reporte = json.load(f)

    vulns = {}
    secretos = {}
    for resultado in reporte.get("Results") or []:
        for v in resultado.get("Vulnerabilities") or []:
            entrada = vulns.setdefault(v["VulnerabilityID"], {
                "severidad": v.get("Severity", ""),
                "titulo": (v.get("Title") or "").replace("\n", " ")[:90],
                "paquetes": set(),
            })
            entrada["paquetes"].add(
                f'{v.get("PkgName")} {v.get("InstalledVersion")} -> {v.get("FixedVersion") or "sin parche"}'
            )
        for s in resultado.get("Secrets") or []:
            secretos.setdefault(s["RuleID"], {
                "severidad": s.get("Severity", ""),
                "titulo": s.get("Title", ""),
                "rutas": set(),
            })["rutas"].add(resultado.get("Target", ""))

    print("vulnerabilities:")
    for cve in sorted(vulns):
        e = vulns[cve]
        print(f"  # {e['severidad']} · {e['titulo']}")
        for p in sorted(e["paquetes"]):
            print(f"  #   {p}")
        print(f"  - id: {cve}")
        print('    statement: ""')
        print(f"    expired_at: {VENCE}")

    if secretos:
        print("secrets:")
        for regla in sorted(secretos):
            e = secretos[regla]
            print(f"  # {e['severidad']} · {e['titulo']}")
            print(f"  - id: {regla}")
            print("    paths:")
            for r in sorted(e["rutas"]):
                print(f'      - "{r}"')
            print('    statement: ""')
            print(f"    expired_at: {VENCE}")

    print(f"# {len(vulns)} CVE únicos, {len(secretos)} reglas de secretos.", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "trivy.json")
