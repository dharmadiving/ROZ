"""Dispatch the offline Community Agent or the isolated practice wizard."""
import sys


def main(argv):
    if argv[:1] == ["desktop"]:
        from roz_runner.desktop import main as desktop
        return desktop(argv[1:])
    if argv[:1] == ["autonomy"]:
        from roz_runner.autonomy_supervisor import main as autonomy
        return autonomy(argv[1:])
    if argv[:1] == ["agent"]:
        from roz_runner.community_cli import main as agent
        return agent(argv[1:])
    if argv[:1] == ["peer-readiness"]:
        from roz_runner.peer_cli import main as wizard
        return wizard(argv[1:])
    print("Use python -ES run_roz.py desktop, agent --help, autonomy --help or "
          "python -ES run_roz.py peer-readiness check --mode local-demo")
    return 0 if argv in (["-h"], ["--help"]) else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
