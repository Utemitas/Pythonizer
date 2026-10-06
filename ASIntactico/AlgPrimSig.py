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