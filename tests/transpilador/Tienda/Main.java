import datos.Inventario;
import java.io.File;
import modelo.Producto;
import modelo.ProductoPerecedero;
import ventas.Caja;
import ventas.SinExistencias;

public class Main {

    public static void main(String[] args) {
        Producto cafe = new Producto("Cafe", 90, 10);
        Producto pan = new ProductoPerecedero("Pan", 12, 5, 2);
        Producto leche = new ProductoPerecedero("Leche", 28, 4, 9);

        Caja caja = new Caja();
        try {
            caja.vender(cafe, 3);
            caja.vender(pan, 5);
            caja.vender(leche, 8);
        } catch (SinExistencias e) {
            System.out.println("No se pudo vender: " + e.getMessage());
        }
        System.out.println("Ventas: " + caja.getVentas() + ", total $" + caja.getTotal());

        Producto[] productos = {cafe, pan, leche};
        for (Producto producto : productos) {
            System.out.println(producto.etiqueta());
        }

        Inventario inventario = new Inventario("inventario.dat");
        inventario.guardar(cafe);
        Producto copia = inventario.cargar();
        System.out.println("Recuperado: " + copia.etiqueta());
        new File("inventario.dat").delete();
    }
}
