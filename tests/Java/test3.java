    public class test3{
        public static void main(String[] args) {
            //Enteros
            byte a = 124;
            short b = 666;
            int c = 1224;
            long d = 1262032L;
            /*
            Coma
            Flotante
            */

            float e = 3.12f;
            double f = .14e+12;
                


            Scanner input = new Scanner(System.in);
            int num = 0;
            float num_final;  
            boolean entradaValida = false;
            while(!entradaValida){
                try {
                    System.out.println("Ingresa un numero entre 1 y 5:");
                    num = input.nextInt();
                    if (num >=1 && num <=5){
                        entradaValida = true;
                            

                    } else{
                        System.out.println("Error: El numero debe estar entre 1 y 5.");

                    }
                } catch (Exception E) {
                    // TODO: handle exception
                    System.err.println("Ingresa una entrada valida");

                }
            }
            switch (num) {
                case 1:
                    
                    num_final = (num >> 2) % 4 + (a * b);
                    c += ++num; 
                    entradaValida = (c > b) && (a != 100);
                    break;

                case 2:
                    
                    int mascara = 0b1010;
                    
                    break;

                case 3:
                    
                    num_final = (e <= f) ? (float)(f / e) : (float)(f - e);
                    num--;
                    break;

                case 4:
                    boolean condicion = !(num == 4);
                    num_final = (!condicion) ? (b % c) * e : 0.0f;
                    break;

                case 5:
                    num_final = (float) (d +  ~c);
                    c *= num--;
                    break;
            
                default:
                    num_final = 0.0f;
                    break;
            }

            
            System.out.println("El resultado es: " + num_final);
            input.close();

            // Comentario al azar
            char $c = 'A';
            char _Unicode$ = '\u0041';
            // 1. Ruso (Привет)
            int привет = 256;

            // 2. Chino (你好)
            int 你好 = 101;

        }
    }