package persistencia;

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;
import java.util.Scanner;
import modelo.Persona;

public class ArchivoTexto {
    private String ruta;
    private int escritas = 0;

    public ArchivoTexto(String ruta) {
        this.ruta = ruta;
    }

    public void guardar(Persona persona) {
        try (BufferedWriter escritor = new BufferedWriter(new FileWriter(ruta, true))) {
            escritor.write(persona.aLinea());
            escritor.newLine();
            escritas++;
        } catch (IOException e) {
            System.out.println("Error al guardar: " + e.getMessage());
        }
    }

    public int contarLineas() throws IOException {
        int cuantas = 0;
        BufferedReader lector = new BufferedReader(new FileReader(ruta));
        String linea;
        while ((linea = lector.readLine()) != null) {
            cuantas++;
        }
        lector.close();
        return cuantas;
    }

    public void mostrar() {
        try {
            Scanner entrada = new Scanner(new File(ruta));
            while (entrada.hasNextLine()) {
                System.out.println("> " + entrada.nextLine());
            }
            entrada.close();
        } catch (IOException e) {
            e.printStackTrace();
        }
    }
}
