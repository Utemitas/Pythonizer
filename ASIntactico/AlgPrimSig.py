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

def Primeros(gramatica, estado):
    primeros = set()

    if estado not in gramatica:
        if estado in terminales(gramatica) or estado == 'ε':
            primeros.add(estado)
            return primeros
        raise ValueError(f"Estado '{estado}' no encontrado en la gramática.")

    for produccion in gramatica[estado]:
        for simbolo in produccion:
            if simbolo == 'ε':
                primeros.add('ε')
                break
            elif simbolo in gramatica:
                primeros_simbolo = Primeros(gramatica, simbolo)
                primeros.update(primeros_simbolo - {'ε'})
                if 'ε' not in primeros_simbolo:
                    break
            else:
                primeros.add(simbolo)
                break
    return primeros