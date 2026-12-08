import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from presentacion.comun.splash_screen import SplashScreen
from presentacion.main_window import MainWindow
from presentacion.comun.settings import vscode_light_palette


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Pythonizer")
    app.setStyle("Fusion")
    app.setPalette(vscode_light_palette())  # claro aunque el escritorio use tema oscuro

    # Ventana principal (se crea ya pero no se muestra hasta que termine el splash)
    window = MainWindow()

    splash = SplashScreen()
    splash.show()

    def finish_splash():
        splash.close()
        window.show()

    # Duración total del splash (se puede ajustar). El propio SplashScreen
    # también emite `animationFinished` cuando termina su animación,
    # así que usamos lo que ocurra primero de los dos como red de seguridad.
    splash.animationFinished.connect(finish_splash)
    QTimer.singleShot(6000, finish_splash)  # fallback por si la animación se traba

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

