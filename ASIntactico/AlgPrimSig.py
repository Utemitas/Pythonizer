def parsear_gramatica(texto):
    simbolo_inicial = None
    gramatica = {}

    for nlinea, lineaa in enumerate(texto.splitlines(),start=1):
        linea = lineaa.strip()
        if not linea or linea.startswith('#'):
            continue

        if "->" not in linea:
            raise ValueError(f"Error en la línea {nlinea}: falta '->' en la producción.")
        
        izquierda, derecha = linea.split('->', 1)

        no_terminal = izquierda.strip()
        if not no_terminal:
            raise ValueError(f"Error en la línea {nlinea}: no terminal vacío.")
    
        if simbolo_inicial is None:
            simbolo_inicial = no_terminal
    
        simbolos = derecha.strip().split()
        if not simbolos:
            raise ValueError(f"Error en la línea {nlinea}: lado derecho vacío."
                             f"Si es epsilon, use 'ε'.")
        
        if no_terminal not in gramatica:
            gramatica[no_terminal] = []
            
        gramatica[no_terminal].append(simbolos)
        
    return simbolo_inicial, gramatica

def no_terminales(gramatica):
    return set(gramatica.keys())

def terminales(gramatica):
    simbolos_terminales = set()
    for producciones in gramatica.values():
        for produccion in producciones:
            for simbolo in produccion:
                if simbolo not in gramatica and simbolo != 'ε':
                    simbolos_terminales.add(simbolo)
    return simbolos_terminales

def parsear_gramatica(texto):
    simbolo_inicial = None
    gramatica = {}

    for nlinea, lineaa in enumerate(texto.splitlines(),start=1):
        linea = lineaa.strip()
        if not linea or linea.startswith('#'):
            continue

        if "->" not in linea:
            raise ValueError(f"Error en la línea {nlinea}: falta '->' en la producción.")
        
        izquierda, derecha = linea.split('->', 1)

        no_terminal = izquierda.strip()
        if not no_terminal:
            raise ValueError(f"Error en la línea {nlinea}: no terminal vacío.")
    
        if simbolo_inicial is None:
            simbolo_inicial = no_terminal
    
        simbolos = derecha.strip().split()
        if not simbolos:
            raise ValueError(f"Error en la línea {nlinea}: lado derecho vacío."
                             f"Si es epsilon, use 'ε'.")
        
        if no_terminal not in gramatica:
            gramatica[no_terminal] = []
            
        gramatica[no_terminal].append(simbolos)
        
    return simbolo_inicial, gramatica

def no_terminales(gramatica):
    return set(gramatica.keys())

def terminales(gramatica):
    simbolos_terminales = set()
    for producciones in gramatica.values():
        for produccion in producciones:
            for simbolo in produccion:
                if simbolo not in gramatica and simbolo != 'ε':
                    simbolos_terminales.add(simbolo)
    return simbolos_terminales

def calcular_primeros(gramatica):
    """
    Calcula FIRST de TODOS los no terminales a la vez, por punto fijo:
    se hacen pasadas completas sobre la gramática, actualizando los
    conjuntos, hasta que una pasada entera no agrega nada nuevo.
 
    Dentro de cada producción se usa exactamente la misma lógica de
    siempre (símbolo por símbolo): terminal -> se agrega y se corta;
    no terminal -> se copia lo que YA se tenga acumulado de él hasta
    este momento (aunque esté incompleto) y si es anulable se sigue
    con el próximo símbolo; épsilon -> se agrega y se corta.
 
    La diferencia clave es que aquí nunca se "entra" recursivamente a
    calcular el FIRST de otro símbolo, solo se LEE lo que ya se tiene
    acumulado hasta ahora. Por eso no truena con recursión izquierda:
    en vez de perseguir la respuesta final de inmediato, se deja que
    vaya creciendo pasada tras pasada hasta estabilizarse.
    """
    first = {no_terminal: set() for no_terminal in gramatica}
 
    hubo_cambio = True
    while hubo_cambio:
        hubo_cambio = False
 
        for no_terminal, producciones in gramatica.items():
            for produccion in producciones:
                tamano_antes = len(first[no_terminal])
 
                for simbolo in produccion:
                    if simbolo == 'ε':
                        first[no_terminal].add('ε')
                        break
                    elif simbolo in gramatica:
                        first[no_terminal].update(first[simbolo] - {'ε'})
                        if 'ε' not in first[simbolo]:
                            break
                        # si first[simbolo] trae ε, seguimos con el siguiente símbolo
                    else:
                        first[no_terminal].add(simbolo)
                        break
 
                if len(first[no_terminal]) != tamano_antes:
                    hubo_cambio = True
 
    return first
 
 
def Primeros(gramatica, estado):
    """
    Mismo nombre y misma forma de llamarla que tenías antes
    (Primeros(gramatica, estado)), para que no tengas que cambiar el
    resto de tu código. Por dentro ya no es recursiva: calcula la
    tabla completa con calcular_primeros() y de ahí regresa lo que
    pediste.
    """
    if estado in gramatica:
        tabla = calcular_primeros(gramatica)
        return tabla[estado]
 
    if estado == 'ε' or estado in terminales(gramatica):
        return {estado}
 
    raise ValueError(f"Estado '{estado}' no encontrado en la gramática.")


