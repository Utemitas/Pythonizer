import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

from ui.splash_screen import SplashScreen
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Pythonizer")
    app.setStyle("Fusion")

    # Ventana principal (se crea ya pero no se muestra hasta que termine el splash)
    window = MainWindow()

    splash = SplashScreen()
    splash.show()

    def finish_splash():
        splash.close()
        window.show()

    # Duración total del splash (se puede ajustar). El propio SplashScreen
    # también emite `animationFinished` cuando termina su ciclo de frames,
    # así que usamos lo que ocurra primero de los dos como red de seguridad.
    splash.animationFinished.connect(finish_splash)
    QTimer.singleShot(4000, finish_splash)  # fallback por si no hay frames

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

