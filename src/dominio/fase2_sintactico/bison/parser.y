/*
 *  Analizador sintactico de Java
 *
 *  Compilar:
 *      flex lexer.l
 *      bison -d parser.y
 *      gcc lex.yy.c parser.tab.c -o analizador
 *  Usar:
 *      ./analizador test1.java
 *
*/

%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int yylex(void);
void yyerror(const char *mensaje);

/* Funciones del lexer (lexer.l) */
int iniciarLexer(const char *archivo);
void finalizarLexer(void);
extern int totalErroresLexicos;
extern char *yytext;

FILE *parserSalida = NULL;
int totalErroresSintacticos = 0;

static void reportar(int linea, int columna, const char *construccion);
static const char *produccionDe(const char *construccion);
static int esInicioDeSentencia(int token);


#define NOTA(loc, texto) reportar((loc).first_line, (loc).first_column, texto)
%}

%locations
%error-verbose
%start Compilacion

/* ---------------------------- Tokens ---------------------------------- */

%token FIN 0 "fin de archivo"

/* Palabras reservadas */
%token PR_ABSTRACT "abstract" PR_ASSERT "assert" PR_BOOLEAN "boolean"
%token PR_BREAK "break" PR_BYTE "byte" PR_CASE "case" PR_CATCH "catch"
%token PR_CHAR "char" PR_CLASS "class" PR_CONST "const" PR_CONTINUE "continue"
%token PR_DEFAULT "default" PR_DO "do" PR_DOUBLE "double" PR_ELSE "else"
%token PR_ENUM "enum" PR_EXTENDS "extends" PR_FINAL "final" PR_FINALLY "finally"
%token PR_FLOAT "float" PR_FOR "for" PR_GOTO "goto" PR_IF "if"
%token PR_IMPLEMENTS "implements" PR_IMPORT "import" PR_INSTANCEOF "instanceof"
%token PR_INT "int" PR_INTERFACE "interface" PR_LONG "long" PR_NATIVE "native"
%token PR_NEW "new" PR_PACKAGE "package" PR_PRIVATE "private"
%token PR_PROTECTED "protected" PR_PUBLIC "public" PR_RETURN "return"
%token PR_SHORT "short" PR_STATIC "static" PR_STRICTFP "strictfp"
%token PR_SUPER "super" PR_SWITCH "switch" PR_SYNCHRONIZED "synchronized"
%token PR_THIS "this" PR_THROW "throw" PR_THROWS "throws"
%token PR_TRANSIENT "transient" PR_TRY "try" PR_VOID "void"
%token PR_VOLATILE "volatile" PR_WHILE "while"
%token PR_TRUE "true" PR_FALSE "false" PR_NULL "null" PR_VAR "var"
%token PR_YIELD "yield" PR_RECORD "record" PR_SEALED "sealed"
%token PR_PERMITS "permits" PR_NON_SEALED "non-sealed"

%token PR_MODULE "module" PR_REQUIRES "requires" PR_EXPORTS "exports"
%token PR_OPENS "opens" PR_PROVIDES "provides" PR_USES "uses" PR_WITH "with"
%token PR_TO "to" PR_TRANSITIVE "transitive" PR_OPEN "open"


%token IDENTIFICADOR "identificador"
%token LIT_ENTERO "literal int" LIT_LONG "literal long"
%token LIT_DOUBLE "literal double" LIT_FLOAT "literal float"
%token LIT_CADENA "cadena" LIT_CARACTER "caracter"

%token PUNTOS3 "..." DOBLE_DOSPUNTOS "::" FLECHA "->"
%token IGUAL_IGUAL "==" DIFERENTE "!=" MENOR_IGUAL "<=" MAYOR_IGUAL ">="
%token Y_LOGICO "&&" O_LOGICO "||" INCREMENTO "++" DECREMENTO "--"
%token DESP_IZQ "<<" DESP_DER ">>" DESP_DER_SIN ">>>"
%token MAS_IGUAL "+=" MENOS_IGUAL "-=" POR_IGUAL "*=" DIV_IGUAL "/="
%token Y_IGUAL "&=" O_IGUAL "|=" XOR_IGUAL "^=" MOD_IGUAL "%="
%token DESP_IZQ_IGUAL "<<=" DESP_DER_IGUAL ">>=" DESP_DER_SIN_IGUAL ">>>="


%nonassoc SIN_ELSE
%nonassoc PR_ELSE
%left O_LOGICO
%left Y_LOGICO
%left '|'
%left '^'
%left '&'
%left IGUAL_IGUAL DIFERENTE
%left '<' '>' MENOR_IGUAL MAYOR_IGUAL PR_INSTANCEOF
%left DESP_IZQ DESP_DER DESP_DER_SIN
%left '+' '-'
%left '*' '/' '%'

%%


Compilacion
    : PaqueteOpc Importaciones DeclaracionesTipo
    ;

PaqueteOpc
    : /* vacio */
    | PR_PACKAGE Nombre ';'                      { NOTA(@1, "Declaracion de package"); }
    ;

Importaciones
    : /* vacio */
    | Importaciones Importacion
    ;

Importacion
    : PR_IMPORT EstaticoOpc Nombre PuntoEstrellaOpc ';'
                                                 { NOTA(@1, "Declaracion de import"); }
    ;

EstaticoOpc
    : /* vacio */
    | PR_STATIC
    ;

PuntoEstrellaOpc
    : /* vacio */
    | '.' '*'
    ;

DeclaracionesTipo
    : /* vacio */
    | DeclaracionesTipo DeclaracionTipoRaiz
    ;

DeclaracionTipoRaiz
    : Modificadores DefinicionTipo
    | ';'
    | error
    ;



Ident
    : IDENTIFICADOR
    | PR_MODULE | PR_REQUIRES | PR_EXPORTS | PR_OPENS | PR_PROVIDES
    | PR_USES | PR_WITH | PR_TO | PR_TRANSITIVE | PR_OPEN
    ;

IdentOpc
    : /* vacio */
    | Ident
    ;

Nombre
    : Ident
    | Nombre '.' Ident
    ;

ListaNombres
    : Nombre
    | ListaNombres ',' Nombre
    ;



TipoPrimitivo
    : PR_BYTE | PR_SHORT | PR_INT | PR_LONG
    | PR_CHAR | PR_FLOAT | PR_DOUBLE | PR_BOOLEAN
    ;

Tipo
    : TipoPrimitivo
    | Nombre
    | Nombre ArgsTipo
    | TipoPrimitivo Dimensiones
    | Nombre Dimensiones
    | Nombre ArgsTipo Dimensiones
    ;

TipoRetorno
    : Tipo
    | PR_VOID
    ;

TipoVar
    : Tipo
    | PR_VAR
    ;

Dimensiones
    : '[' ']'
    | Dimensiones '[' ']'
    ;

DimensionesOpc
    : /* vacio */
    | Dimensiones
    ;

ArgsTipo
    : '<' '>'
    | '<' ListaArgsTipo '>'
    ;

ArgsTipoOpc
    : /* vacio */
    | ArgsTipo
    ;

ListaArgsTipo
    : ArgTipo
    | ListaArgsTipo ',' ArgTipo
    ;

ArgTipo
    : Tipo
    | '?'
    | '?' PR_EXTENDS Tipo
    | '?' PR_SUPER Tipo
    ;

ListaTipos
    : Tipo
    | ListaTipos ',' Tipo
    ;

ParamsTipo
    : '<' ListaParamsTipo '>'
    ;

ParamsTipoOpc
    : /* vacio */
    | ParamsTipo
    ;

ListaParamsTipo
    : ParamTipo
    | ListaParamsTipo ',' ParamTipo
    ;

ParamTipo
    : Ident
    | Ident PR_EXTENDS ListaLimites
    ;

ListaLimites
    : Tipo
    | ListaLimites '&' Tipo
    ;


Modificadores
    : /* vacio */
    | Modificadores Modificador
    ;

Modificador
    : Anotacion
    | PR_PUBLIC | PR_PROTECTED | PR_PRIVATE | PR_ABSTRACT | PR_STATIC
    | PR_FINAL | PR_SYNCHRONIZED | PR_NATIVE | PR_STRICTFP | PR_TRANSIENT
    | PR_VOLATILE | PR_DEFAULT | PR_SEALED | PR_NON_SEALED
    ;

Anotacion
    : '@' Nombre
    | '@' Nombre '(' ArgumentosOpc ')'
    ;

DefinicionTipo
    : PR_CLASS                                   { NOTA(@1, "Declaracion de class"); }
      Ident ParamsTipoOpc ExtiendeOpc ImplementaOpc PermiteOpc CuerpoClase
    | PR_INTERFACE                               { NOTA(@1, "Declaracion de interface"); }
      Ident ParamsTipoOpc ExtiendeInterfazOpc PermiteOpc CuerpoClase
    | PR_ENUM                                    { NOTA(@1, "Declaracion de enum"); }
      Ident ImplementaOpc CuerpoEnum
    | PR_RECORD                                  { NOTA(@1, "Declaracion de record"); }
      Ident ParamsTipoOpc '(' ListaParametrosOpc ')' ImplementaOpc CuerpoClase
    ;

ExtiendeOpc
    : /* vacio */
    | PR_EXTENDS Tipo
    ;

ExtiendeInterfazOpc
    : /* vacio */
    | PR_EXTENDS ListaTipos
    ;

ImplementaOpc
    : /* vacio */
    | PR_IMPLEMENTS ListaTipos
    ;

PermiteOpc
    : /* vacio */
    | PR_PERMITS ListaTipos
    ;

CuerpoClase
    : '{' ListaMiembros '}'
    ;

CuerpoClaseOpc
    : /* vacio */
    | CuerpoClase
    ;

ListaMiembros
    : /* vacio */
    | ListaMiembros MiembroClase
    ;

MiembroClase
    : ';'
    | Modificadores Bloque                       { NOTA(@2, "Bloque inicializador"); }
    | Modificadores DefinicionTipo
    | Modificadores TipoRetorno Ident            { NOTA(@3, "Declaracion de metodo"); }
      '(' ListaParametrosOpc ')' DimensionesOpc ThrowsOpc CuerpoMetodo
    | Modificadores ParamsTipo TipoRetorno Ident { NOTA(@4, "Declaracion de metodo generico"); }
      '(' ListaParametrosOpc ')' DimensionesOpc ThrowsOpc CuerpoMetodo
    | Modificadores Ident                        { NOTA(@2, "Declaracion de constructor"); }
      '(' ListaParametrosOpc ')' ThrowsOpc Bloque
    | Modificadores TipoRetorno ListaDeclaradores ';'
                                                 { NOTA(@3, "Declaracion de campo"); }
    | error                                      /* recuperacion a nivel de miembro */
    ;

CuerpoMetodo
    : Bloque
    | ';'
    ;

ThrowsOpc
    : /* vacio */
    | PR_THROWS ListaNombres
    ;

ListaParametrosOpc
    : /* vacio */
    | ListaParametros
    ;

ListaParametros
    : Parametro
    | ListaParametros ',' Parametro
    ;

Parametro
    : ModsVar Tipo Ident DimensionesOpc
    | ModsVar Tipo PUNTOS3 Ident
    ;

ModsVar
    : /* vacio */
    | ModsVar PR_FINAL
    ;

CuerpoEnum
    : '{' ConstantesEnum MiembrosEnumOpc '}'
    ;

ConstantesEnum
    : /* vacio */
    | ListaConstantesEnum
    | ListaConstantesEnum ','
    ;

ListaConstantesEnum
    : ConstanteEnum
    | ListaConstantesEnum ',' ConstanteEnum
    ;

ConstanteEnum
    : Ident ArgsEnumOpc CuerpoClaseOpc
    ;

ArgsEnumOpc
    : /* vacio */
    | '(' ArgumentosOpc ')'
    ;

MiembrosEnumOpc
    : /* vacio */
    | ';' ListaMiembros
    ;


DeclaracionVarLocal
    : TipoVar ListaDeclaradores
    | PR_FINAL TipoVar ListaDeclaradores
    ;

ListaDeclaradores
    : Declarador
    | ListaDeclaradores ',' Declarador
    ;

Declarador
    : Ident DimensionesOpc InicializadorOpc
    ;

InicializadorOpc
    : /* vacio */
    | '=' Inicializador
    ;

Inicializador
    : Expresion
    | InicializadorArreglo
    ;

InicializadorArreglo
    : '{' '}'
    | '{' ListaInicializadores '}'
    | '{' ListaInicializadores ',' '}'
    ;

ListaInicializadores
    : Inicializador
    | ListaInicializadores ',' Inicializador
    ;


Bloque
    : '{' ListaSentenciasBloque '}'
    ;

ListaSentenciasBloque
    : /* vacio */
    | ListaSentenciasBloque SentenciaBloque
    ;

SentenciaBloque
    : DeclaracionVarLocal ';'                    { NOTA(@1, "Declaracion de variable local"); }
    | DefinicionTipo
    | Sentencia
    | error ';'
    ;

Sentencia
    : ';'
    | Bloque
    | ExpSentencia ';'                           { NOTA(@1, "Sentencia de expresion"); }
    | SentIf
    | SentWhile
    | SentDo
    | SentFor
    | SentSwitch
    | SentReturn
    | SentBreak
    | SentContinue
    | SentThrow
    | SentTry
    | SentSynchronized
    | SentAssert
    | SentYield
    | SentLabel
    ;

ExpSentencia
    : Asignacion
    | PreIncremento
    | PreDecremento
    | PostIncremento
    | PostDecremento
    | LlamadaMetodo
    | NuevoObjeto
    ;

ListaExpSentencia
    : ExpSentencia
    | ListaExpSentencia ',' ExpSentencia
    ;

SentIf
    : PR_IF                                      { NOTA(@1, "Sentencia if"); }
      '(' Expresion ')' Sentencia ElseOpc
    ;

ElseOpc
    : /* vacio */ %prec SIN_ELSE
    | PR_ELSE                                    { NOTA(@1, "Clausula else"); }
      Sentencia
    ;

SentWhile
    : PR_WHILE                                   { NOTA(@1, "Sentencia while"); }
      '(' Expresion ')' Sentencia
    ;

SentDo
    : PR_DO                                      { NOTA(@1, "Sentencia do-while"); }
      Sentencia PR_WHILE '(' Expresion ')' ';'
    ;

SentFor
    : PR_FOR                                     { NOTA(@1, "Sentencia for"); }
      '(' CabeceraFor ')' Sentencia
    ;

CabeceraFor
    : InicioFor ';' ExpresionOpc ';' ListaActualizacionOpc
    | DeclaracionVarLocal ':' Expresion
    ;

InicioFor
    : /* vacio */
    | ListaExpSentencia
    | DeclaracionVarLocal
    ;

ListaActualizacionOpc
    : /* vacio */
    | ListaExpSentencia
    ;

SentSwitch
    : PR_SWITCH                                  { NOTA(@1, "Sentencia switch"); }
      '(' Expresion ')' CuerpoSwitch
    ;

CuerpoSwitch
    : '{' '}'
    | '{' GruposSwitch '}'
    | '{' ReglasSwitch '}'
    ;

GruposSwitch
    : GrupoSwitch
    | GruposSwitch GrupoSwitch
    ;

GrupoSwitch
    : EtiquetaSwitch ':' ListaSentenciasBloque
    ;

ReglasSwitch
    : ReglaSwitch
    | ReglasSwitch ReglaSwitch
    ;

ReglaSwitch
    : EtiquetaSwitch FLECHA Expresion ';'
    | EtiquetaSwitch FLECHA Bloque
    | EtiquetaSwitch FLECHA SentThrow
    ;

EtiquetaSwitch
    : PR_CASE ListaExpCondicional                { NOTA(@1, "Etiqueta case"); }
    | PR_DEFAULT                                 { NOTA(@1, "Etiqueta default"); }
    ;

ListaExpCondicional
    : ExpCondicional
    | ListaExpCondicional ',' ExpCondicional
    ;

SentReturn
    : PR_RETURN ExpresionOpc ';'                 { NOTA(@1, "Sentencia return"); }
    ;

SentBreak
    : PR_BREAK IdentOpc ';'                      { NOTA(@1, "Sentencia break"); }
    ;

SentContinue
    : PR_CONTINUE IdentOpc ';'                   { NOTA(@1, "Sentencia continue"); }
    ;

SentThrow
    : PR_THROW Expresion ';'                     { NOTA(@1, "Sentencia throw"); }
    ;

SentYield
    : PR_YIELD Expresion ';'                     { NOTA(@1, "Sentencia yield"); }
    ;

SentAssert
    : PR_ASSERT Expresion ';'                    { NOTA(@1, "Sentencia assert"); }
    | PR_ASSERT Expresion ':' Expresion ';'      { NOTA(@1, "Sentencia assert"); }
    ;

SentSynchronized
    : PR_SYNCHRONIZED                            { NOTA(@1, "Sentencia synchronized"); }
      '(' Expresion ')' Bloque
    ;

SentLabel
    : Ident ':' Sentencia                        { NOTA(@1, "Sentencia con etiqueta"); }
    ;

SentTry
    : PR_TRY                                     { NOTA(@1, "Sentencia try"); }
      CuerpoTry
    ;

CuerpoTry
    : Bloque ListaCatch FinallyOpc
    | Bloque ClausulaFinally
    | '(' ListaRecursos PuntoComaOpc ')' Bloque ListaCatchOpc FinallyOpc
    ;

ListaRecursos
    : Recurso
    | ListaRecursos ';' Recurso
    ;

Recurso
    : DeclaracionVarLocal
    | Nombre
    ;

PuntoComaOpc
    : /* vacio */
    | ';'
    ;

ListaCatchOpc
    : /* vacio */
    | ListaCatch
    ;

ListaCatch
    : Catch
    | ListaCatch Catch
    ;

Catch
    : PR_CATCH                                   { NOTA(@1, "Clausula catch"); }
      '(' ModsVar ListaNombresCatch Ident ')' Bloque
    ;

ListaNombresCatch
    : Nombre
    | ListaNombresCatch '|' Nombre
    ;

FinallyOpc
    : /* vacio */
    | ClausulaFinally
    ;

ClausulaFinally
    : PR_FINALLY                                 { NOTA(@1, "Clausula finally"); }
      Bloque
    ;


ExpresionOpc
    : /* vacio */
    | Expresion
    ;

Expresion
    : ExpCondicional
    | Asignacion
    | Lambda
    ;

ExpCondicional
    : ExpBinaria
    | ExpBinaria '?' Expresion ':' ExpCondicional
    ;


ExpBinaria
    : ExpUnaria
    | ExpBinaria O_LOGICO ExpBinaria
    | ExpBinaria Y_LOGICO ExpBinaria
    | ExpBinaria '|' ExpBinaria
    | ExpBinaria '^' ExpBinaria
    | ExpBinaria '&' ExpBinaria
    | ExpBinaria IGUAL_IGUAL ExpBinaria
    | ExpBinaria DIFERENTE ExpBinaria
    | ExpBinaria '<' ExpBinaria
    | ExpBinaria '>' ExpBinaria
    | ExpBinaria MENOR_IGUAL ExpBinaria
    | ExpBinaria MAYOR_IGUAL ExpBinaria
    | ExpBinaria PR_INSTANCEOF Nombre
    | ExpBinaria DESP_IZQ ExpBinaria
    | ExpBinaria DESP_DER ExpBinaria
    | ExpBinaria DESP_DER_SIN ExpBinaria
    | ExpBinaria '+' ExpBinaria
    | ExpBinaria '-' ExpBinaria
    | ExpBinaria '*' ExpBinaria
    | ExpBinaria '/' ExpBinaria
    | ExpBinaria '%' ExpBinaria
    ;

ExpUnaria
    : PreIncremento
    | PreDecremento
    | '+' ExpUnaria
    | '-' ExpUnaria
    | ExpUnariaSinSigno
    ;

ExpUnariaSinSigno
    : ExpPostfija
    | '~' ExpUnaria
    | '!' ExpUnaria
    | Conversion
    | ExpSwitch
    ;

PreIncremento
    : INCREMENTO ExpUnaria
    ;

PreDecremento
    : DECREMENTO ExpUnaria
    ;

ExpPostfija
    : Primario
    | Nombre
    | PostIncremento
    | PostDecremento
    ;

PostIncremento
    : ExpPostfija INCREMENTO
    ;

PostDecremento
    : ExpPostfija DECREMENTO
    ;


Conversion
    : '(' TipoPrimitivo ')' ExpUnaria
    | '(' TipoPrimitivo Dimensiones ')' ExpUnariaSinSigno
    | '(' Nombre Dimensiones ')' ExpUnariaSinSigno
    | '(' Expresion ')' ExpUnariaSinSigno
    ;

ExpSwitch
    : PR_SWITCH '(' Expresion ')' CuerpoSwitch
    ;

Asignacion
    : Izquierda OperadorAsignacion Expresion
    ;

Izquierda
    : Nombre
    | AccesoCampo
    | AccesoArreglo
    ;

OperadorAsignacion
    : '=' | MAS_IGUAL | MENOS_IGUAL | POR_IGUAL | DIV_IGUAL | MOD_IGUAL
    | Y_IGUAL | O_IGUAL | XOR_IGUAL
    | DESP_IZQ_IGUAL | DESP_DER_IGUAL | DESP_DER_SIN_IGUAL
    ;

Lambda
    : Ident FLECHA CuerpoLambda
    | '(' ')' FLECHA CuerpoLambda
    | '(' Expresion ')' FLECHA CuerpoLambda
    | '(' Expresion ',' ListaExpresiones ')' FLECHA CuerpoLambda
    ;

CuerpoLambda
    : Expresion
    | Bloque
    ;

Primario
    : PrimarioSinArreglo
    | NuevoArreglo
    ;

PrimarioSinArreglo
    : Literal
    | PR_THIS
    | '(' Expresion ')'
    | NuevoObjeto
    | AccesoCampo
    | AccesoArreglo
    | LlamadaMetodo
    | ReferenciaMetodo
    ;

Literal
    : LIT_ENTERO | LIT_LONG | LIT_FLOAT | LIT_DOUBLE
    | LIT_CARACTER | LIT_CADENA
    | PR_TRUE | PR_FALSE | PR_NULL
    ;

AccesoCampo
    : Primario '.' Ident
    | PR_SUPER '.' Ident
    ;

AccesoArreglo
    : Nombre '[' Expresion ']'
    | PrimarioSinArreglo '[' Expresion ']'
    ;

LlamadaMetodo
    : Nombre '(' ArgumentosOpc ')'
    | Primario '.' Ident '(' ArgumentosOpc ')'
    | PR_SUPER '.' Ident '(' ArgumentosOpc ')'
    | PR_THIS '(' ArgumentosOpc ')'
    | PR_SUPER '(' ArgumentosOpc ')'
    ;

ReferenciaMetodo
    : Nombre DOBLE_DOSPUNTOS Ident
    | Nombre DOBLE_DOSPUNTOS PR_NEW
    | Primario DOBLE_DOSPUNTOS Ident
    | PR_SUPER DOBLE_DOSPUNTOS Ident
    ;

NuevoObjeto
    : PR_NEW Nombre ArgsTipoOpc '(' ArgumentosOpc ')' CuerpoClaseOpc
    ;

NuevoArreglo
    : PR_NEW TipoPrimitivo ListaDimExpr DimensionesOpc
    | PR_NEW Nombre ListaDimExpr DimensionesOpc
    | PR_NEW TipoPrimitivo Dimensiones InicializadorArreglo
    | PR_NEW Nombre Dimensiones InicializadorArreglo
    ;

ListaDimExpr
    : '[' Expresion ']'
    | ListaDimExpr '[' Expresion ']'
    ;

ArgumentosOpc
    : /* vacio */
    | ListaExpresiones
    ;

ListaExpresiones
    : Expresion
    | ListaExpresiones ',' Expresion
    ;

%%


static const char *produccionDe(const char *construccion) {
    if (strcmp(construccion, "Declaracion de package") == 0)
        return "PaqueteOpc -> PR_PACKAGE Nombre ';'";
    if (strcmp(construccion, "Declaracion de import") == 0)
        return "Importacion -> PR_IMPORT EstaticoOpc Nombre PuntoEstrellaOpc ';'";
    if (strcmp(construccion, "Declaracion de class") == 0)
        return "DefinicionTipo -> PR_CLASS Ident ParamsTipoOpc ExtiendeOpc ImplementaOpc PermiteOpc CuerpoClase";
    if (strcmp(construccion, "Declaracion de interface") == 0)
        return "DefinicionTipo -> PR_INTERFACE Ident ParamsTipoOpc ExtiendeInterfazOpc PermiteOpc CuerpoClase";
    if (strcmp(construccion, "Declaracion de enum") == 0)
        return "DefinicionTipo -> PR_ENUM Ident ImplementaOpc CuerpoEnum";
    if (strcmp(construccion, "Declaracion de record") == 0)
        return "DefinicionTipo -> PR_RECORD Ident ParamsTipoOpc '(' ListaParametrosOpc ')' ImplementaOpc CuerpoClase";
    if (strcmp(construccion, "Bloque inicializador") == 0)
        return "MiembroClase -> Modificadores Bloque";
    if (strcmp(construccion, "Declaracion de metodo") == 0)
        return "MiembroClase -> Modificadores TipoRetorno Ident '(' ListaParametrosOpc ')' DimensionesOpc ThrowsOpc CuerpoMetodo";
    if (strcmp(construccion, "Declaracion de metodo generico") == 0)
        return "MiembroClase -> Modificadores ParamsTipo TipoRetorno Ident '(' ListaParametrosOpc ')' DimensionesOpc ThrowsOpc CuerpoMetodo";
    if (strcmp(construccion, "Declaracion de constructor") == 0)
        return "MiembroClase -> Modificadores Ident '(' ListaParametrosOpc ')' ThrowsOpc Bloque";
    if (strcmp(construccion, "Declaracion de campo") == 0)
        return "MiembroClase -> Modificadores TipoRetorno ListaDeclaradores ';'";
    if (strcmp(construccion, "Declaracion de variable local") == 0)
        return "SentenciaBloque -> DeclaracionVarLocal ';'";
    if (strcmp(construccion, "Sentencia de expresion") == 0)
        return "Sentencia -> ExpSentencia ';'";
    if (strcmp(construccion, "Sentencia if") == 0)
        return "SentIf -> PR_IF '(' Expresion ')' Sentencia ElseOpc";
    if (strcmp(construccion, "Clausula else") == 0)
        return "ElseOpc -> PR_ELSE Sentencia";
    if (strcmp(construccion, "Sentencia while") == 0)
        return "SentWhile -> PR_WHILE '(' Expresion ')' Sentencia";
    if (strcmp(construccion, "Sentencia do-while") == 0)
        return "SentDo -> PR_DO Sentencia PR_WHILE '(' Expresion ')' ';'";
    if (strcmp(construccion, "Sentencia for") == 0)
        return "SentFor -> PR_FOR '(' CabeceraFor ')' Sentencia";
    if (strcmp(construccion, "Sentencia switch") == 0)
        return "SentSwitch -> PR_SWITCH '(' Expresion ')' CuerpoSwitch";
    if (strcmp(construccion, "Etiqueta case") == 0)
        return "EtiquetaSwitch -> PR_CASE ListaExpCondicional";
    if (strcmp(construccion, "Etiqueta default") == 0)
        return "EtiquetaSwitch -> PR_DEFAULT";
    if (strcmp(construccion, "Sentencia return") == 0)
        return "SentReturn -> PR_RETURN ExpresionOpc ';'";
    if (strcmp(construccion, "Sentencia break") == 0)
        return "SentBreak -> PR_BREAK IdentOpc ';'";
    if (strcmp(construccion, "Sentencia continue") == 0)
        return "SentContinue -> PR_CONTINUE IdentOpc ';'";
    if (strcmp(construccion, "Sentencia throw") == 0)
        return "SentThrow -> PR_THROW Expresion ';'";
    if (strcmp(construccion, "Sentencia yield") == 0)
        return "SentYield -> PR_YIELD Expresion ';'";
    if (strcmp(construccion, "Sentencia assert") == 0)
        return "SentAssert -> PR_ASSERT Expresion ';' o PR_ASSERT Expresion ':' Expresion ';'";
    if (strcmp(construccion, "Sentencia synchronized") == 0)
        return "SentSynchronized -> PR_SYNCHRONIZED '(' Expresion ')' Bloque";
    if (strcmp(construccion, "Sentencia con etiqueta") == 0)
        return "SentLabel -> Ident ':' Sentencia";
    if (strcmp(construccion, "Sentencia try") == 0)
        return "SentTry -> PR_TRY CuerpoTry";
    if (strcmp(construccion, "Clausula catch") == 0)
        return "Catch -> PR_CATCH '(' ModsVar ListaNombresCatch Ident ')' Bloque";
    if (strcmp(construccion, "Clausula finally") == 0)
        return "ClausulaFinally -> PR_FINALLY Bloque";
    return "-";
}

static void reportar(int linea, int columna, const char *construccion) {
    fprintf(parserSalida, "%-10d %-10d %-10s %-100s | %s\n",
            linea, columna, "Válido", produccionDe(construccion), construccion);
}

static int esInicioDeSentencia(int token) {
    switch (token) {
        case PR_ABSTRACT:
        case PR_ASSERT:
        case PR_BOOLEAN:
        case PR_BREAK:
        case PR_BYTE:
        case PR_CHAR:
        case PR_CLASS:
        case PR_CONTINUE:
        case PR_DOUBLE:
        case PR_FINAL:
        case PR_FLOAT:
        case PR_FOR:
        case PR_IF:
        case PR_INT:
        case PR_LONG:
        case PR_NEW:
        case PR_RETURN:
        case PR_SHORT:
        case PR_THROW:
        case PR_TRY:
        case PR_VAR:
        case PR_WHILE:
        case IDENTIFICADOR:
        case '{':
        case '}':
        case ';':
            return 1;
        default:
            return 0;
    }
}


static void reemplazar(char *texto, size_t max, const char *buscar, const char *nuevo) {
    char resultado[1024];
    char *pos;
    char *origen = texto;
    size_t usado = 0;

    resultado[0] = '\0';
    while ((pos = strstr(origen, buscar)) != NULL) {
        size_t antes = (size_t)(pos - origen);
        if (usado + antes + strlen(nuevo) + 1 >= sizeof(resultado)) break;
        memcpy(resultado + usado, origen, antes);
        usado += antes;
        memcpy(resultado + usado, nuevo, strlen(nuevo));
        usado += strlen(nuevo);
        origen = pos + strlen(buscar);
    }
    if (usado + strlen(origen) + 1 < sizeof(resultado)) {
        strcpy(resultado + usado, origen);
        strncpy(texto, resultado, max - 1);
        texto[max - 1] = '\0';
    }
}

void yyerror(const char *mensaje) {
    char texto[1024];

    strncpy(texto, mensaje, sizeof(texto) - 1);
    texto[sizeof(texto) - 1] = '\0';

    reemplazar(texto, sizeof(texto), "syntax error", "Error sintactico");
    reemplazar(texto, sizeof(texto), "unexpected", "token inesperado");
    reemplazar(texto, sizeof(texto), "expecting", "se esperaba");
    reemplazar(texto, sizeof(texto), " or ", " o ");

    if (strstr(texto, "se esperaba ++ o --") != NULL &&
        esInicioDeSentencia(yychar)) {
        reemplazar(texto, sizeof(texto), "se esperaba ++ o --",
                   "se esperaba ';'");
    }

    totalErroresSintacticos++;

    if (yychar > 0)
        fprintf(parserSalida, "%-10d %-10d %-10s %-100s | %s (lexema '%s')\n",
                yylloc.first_line, yylloc.first_column, "ERROR", "-",
                texto, yytext);
    else
        fprintf(parserSalida, "%-10d %-10d %-10s %-100s | %s\n",
                yylloc.first_line, yylloc.first_column, "ERROR", "-", texto);
}

int main(int argc, char **argv) {
    int abortado;

    /* Solo Flex: lee el archivo completo sin que un error sintactico lo detenga. */
    if (argc == 3 && strcmp(argv[1], "--solo-lexer") == 0) {
        if (!iniciarLexer(argv[2])) {
            fprintf(stderr, "No se pudo abrir el archivo de entrada o crear los archivos de salida\n");
            return 1;
        }
        while (yylex() != 0) { }
        finalizarLexer();
        return 0;
    }

    if (argc < 2) {
        fprintf(stderr, "Uso: %s [--solo-lexer] <archivo.java>\n", argv[0]);
        return 1;
    }

    parserSalida = fopen("parser.txt", "w");
    if (parserSalida == NULL || !iniciarLexer(argv[1])) {
        fprintf(stderr, "No se pudo abrir el archivo de entrada o crear los archivos de salida\n");
        if (parserSalida != NULL) fclose(parserSalida);
        return 1;
    }

    fprintf(parserSalida, "Analisis sintactico de: %s\n\n", argv[1]);
    fprintf(parserSalida, "%-10s %-10s %-10s %-100s | %s\n",
            "No linea", "Columna", "Estatus", "Produccion", "Descripcion");

    abortado = yyparse();

    fprintf(parserSalida, "\n----------------------------------------------------\n");
    fprintf(parserSalida, "Errores lexicos    : %d (ver errores.txt)\n", totalErroresLexicos);
    fprintf(parserSalida, "Errores sintacticos: %d\n", totalErroresSintacticos);
    if (abortado)
        fprintf(parserSalida, "Resultado: el analisis se detuvo, no fue posible recuperarse del error\n");
    else if (totalErroresSintacticos == 0)
        fprintf(parserSalida, "Resultado: analisis sintactico CORRECTO\n");
    else
        fprintf(parserSalida, "Resultado: analisis sintactico INCORRECTO\n");



    finalizarLexer();
    fclose(parserSalida);
    return (abortado || totalErroresSintacticos > 0) ? 1 : 0;
}
