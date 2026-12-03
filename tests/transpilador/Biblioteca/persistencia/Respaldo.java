package persistencia;

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;
import servicio.Catalogo;

public class Respaldo {
    private String ruta;

    public Respaldo(String ruta) {
        this.ruta = ruta;
    }

    public void guardar(Catalogo catalogo) {
        try (BufferedWriter escritor = new BufferedWriter(new FileWriter(ruta))) {
            for (int i = 0; i < catalogo.getCantidad(); i++) {
                escritor.write(catalogo.obtener(i).ficha());
                escritor.newLine();
            }
        } catch (IOException e) {
            System.out.println("Error al guardar: " + e.getMessage());
        }
    }

    public void mostrar() {
        try (BufferedReader lector = new BufferedReader(new FileReader(ruta))) {
            String linea;
            while ((linea = lector.readLine()) != null) {
                System.out.println("> " + linea);
            }
        } catch (IOException e) {
            System.out.println("Error al leer: " + e.getMessage());
        }
    }
}
