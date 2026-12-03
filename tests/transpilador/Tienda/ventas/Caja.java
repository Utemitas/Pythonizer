package ventas;

import modelo.Producto;

public class Caja {
    private int total = 0;
    private int ventas = 0;

    public void vender(Producto producto, int cantidad) throws SinExistencias {
        if (cantidad > producto.getExistencias()) {
            throw new SinExistencias("faltan existencias de " + producto.getNombre());
        }
        producto.descontar(cantidad);
        int importe = producto.getPrecio() * cantidad;
        total += importe;
        ventas++;
        System.out.println(cantidad + " x " + producto.getNombre() + " = $" + importe);
    }

    public int getTotal() {
        return total;
    }

    public int getVentas() {
        return ventas;
    }
}
