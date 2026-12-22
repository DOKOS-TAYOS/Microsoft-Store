"""Keep the upstream launcher an imported module, preserving its resource root."""


def main():
    from scripts.desktop import main as upstream_main

    try:
        upstream_main()
    except SystemExit as exc:
        # The GUI bootloader has no console. Do not display arbitrary exceptions
        # or configuration values (which may contain private information).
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
