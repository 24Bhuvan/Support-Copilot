"""Create local development secrets once, without printing or replacing them."""

from pathlib import Path
from secrets import token_hex


def initialize(root: Path) -> bool:
    template = (root / ".env.example").read_text(encoding="utf-8-sig")
    for key in ("POSTGRES_PASSWORD", "USER_API_KEY", "ADMIN_API_KEY"):
        marker = f"{key}=\n"
        if template.count(marker) != 1:
            raise ValueError(f"Expected one empty {key} in the template")
        template = template.replace(marker, f"{key}={token_hex(32)}\n")
    try:
        with (root / ".env").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(template)
    except FileExistsError:
        return False
    return True


if __name__ == "__main__":
    print("Created .env" if initialize(Path.cwd()) else "Preserved existing .env")
