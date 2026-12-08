public class Seleccion {
    static final int MAXIMO = 9;

    static String dia(int n) {
        switch (n) {
            case 1: return "lunes";
            case 2: return "martes";
            case 6:
            case 7: return "fin de semana";
            default: return "otro";
        }
    }

    static int acumular(int n) {
        int total = 0;
        switch (n) {
            case 1: total += 1;
            case 2: total += 10;
            case 3: total += 100; break;
            default: total = -1;
            case 4: total += 1000;
        }
        return total;
    }

    static String letra(char c) {
        String tipo = "";
        switch (c) {
            case 'a': case 'e': case 'i': case 'o': case 'u':
                tipo = "vocal";
                break;
            case ' ':
                tipo = "espacio";
                break;
            default:
                tipo = "consonante";
                break;
        }
        return tipo;
    }

    static int precio(String fruta, boolean oferta) {
        int precio = 0;
        switch (fruta) {
            case "manzana_roja":
                precio = 10;
                if (oferta) break;
                precio = 15;
                break;
            case "pera":
                if (oferta) {
                    precio = 5;
                } else {
                    precio = 8;
                    break;
                }
                precio++;
                break;
        }
        return precio;
    }

    static int conTry(int n) {
        int r = 0;
        switch (n) {
            case 1:
                try {
                    r = 10 / (n - 1);
                    break;
                } catch (ArithmeticException e) {
                    r = -5;
                    if (n == 1) break;
                }
                r = 99;
                break;
            default:
                r = 7;
        }
        return r;
    }

    public static void main(String[] args) {
        final int BASE = 2;
        final int TRIPLE = BASE * 3;
        for (int i = 0; i <= 8; i++) {
            System.out.println(i + " " + dia(i) + " " + acumular(i));
        }
        String texto = "hola eh";
        for (int i = 0; i < texto.length(); i++) {
            System.out.println(texto.charAt(i) + ": " + letra(texto.charAt(i)));
        }
        System.out.println(precio("manzana_roja", true) + " " + precio("manzana_roja", false));
        System.out.println(precio("pera", true) + " " + precio("pera", false) + " " + precio("uva", true));
        System.out.println(conTry(1) + " " + conTry(2));
        for (int i = 0; i < 12; i++) {
            switch (i) {
                case BASE: System.out.println("base"); break;
                case TRIPLE: System.out.println("triple"); break;
                case MAXIMO: System.out.println("maximo"); break;
                case 4 + 1:
                    for (int j = 0; j < 5; j++) {
                        if (j == 2) {
                            break;
                        }
                        System.out.println("interno " + j);
                    }
                    break;
                case 3: continue;
                default:
                    switch (i % 2) {
                        case 0: System.out.println("par " + i); break;
                        case 1: System.out.println("impar " + i); break;
                    }
            }
            System.out.println("fin " + i);
        }
        switch (args.length) {
            case -1: System.out.println("nunca"); break;
            case 0: break;
        }
    }
}
