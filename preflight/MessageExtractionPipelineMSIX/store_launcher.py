"""Store candidate entry point; the canonical source keeps its full default."""

def main():
    from scripts.desktop import main as upstream_main

    try:
        # Fixed by this distribution, not a command-line or user setting.
        # Deliberately do not fall back if the pinned source lacks this API.
        upstream_main(local_only=True)
    except SystemExit as exc:
        if exc.code not in (None, 0):
            from tkinter import messagebox

            messagebox.showerror(
                "Message Extraction Pipeline",
                "No se pudo iniciar. Comprueba que la aplicación no esté ya "
                "abierta y conserva el archivo de configuración existente.",
            )
        raise


if __name__ == "__main__":
    main()
