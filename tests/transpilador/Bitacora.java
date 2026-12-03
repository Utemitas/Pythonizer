import java.io.BufferedReader;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;

public class Bitacora {

    public static void main(String[] args) {
        String ruta = "bitacora.txt";
        String[] eventos = {"inicio", "captura", "reporte", "cierre"};

        try (PrintWriter salida = new PrintWriter(new FileWriter(ruta))) {
            int numero = 1;
            for (String evento : eventos) {
                salida.println(numero + ". " + evento);
                numero++;
            }
        } catch (IOException e) {
            System.out.println("No se pudo escribir: " + e.getMessage());
        }

        try (BufferedReader entrada = new BufferedReader(new FileReader(ruta))) {
            String linea = entrada.readLine();
            while (linea != null) {
                System.out.println(linea);
                linea = entrada.readLine();
            }
        } catch (IOException e) {
            System.out.println("No se pudo leer: " + e.getMessage());
        }

        File archivo = new File(ruta);
        System.out.println("Existe: " + archivo.exists());
        archivo.delete();
        System.out.println("Existe: " + archivo.exists());
    }
}
