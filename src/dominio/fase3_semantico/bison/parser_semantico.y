%{
#include <ctype.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "parser_semantico.tab.h"

int yylex(void);
void yyerror(const char *mensaje);
int iniciarLexer(const char *archivo);
void finalizarLexer(void);
extern int totalErroresLexicos;
extern int yylineno;
extern YYLTYPE yylloc;

typedef struct {
    char nombre[256];
    char tipo[64];
    char valor[1024];
    char ambito[256];
    int nivel;
    int visible;        /* 0 desde que se cierra el bloque que lo declara */
    int linea;
} SimboloSemantico;

#define MAX_SIMBOLOS 4096
static SimboloSemantico simbolos[MAX_SIMBOLOS];
static int cantidadSimbolos = 0;
static int erroresSemanticos = 0;
static int erroresSintacticos = 0;
static FILE *archivoErrores = NULL;
static char ambitoActual[256] = "<campos>";
static char tipoDeclaracion[64] = "desconocido";
static char modificadoresActuales[128] = "";
static char nombreClase[256] = "";
static char clasePrincipal[256] = "";   /* primera clase con static void main */
static int cantidadClases = 0;
static char ambitoCampos[300] = "<campos>";
static int nivelBloque = 0;             /* bloques abiertos dentro del método */

/* switch abiertos, del más externo al más interno */
#define MAX_SWITCH 64
static struct { char *selector; char *omision; } switches[MAX_SWITCH];
static int switchesAbiertos = 0;
static unsigned int secuenciaMetodo = 0;
static int tieneMainEstatico = 0;
static char *traduccion = NULL;

static char *formatear(const char *formato, ...);
static char *unir(const char *a, const char *b);
static char *unir3(const char *a, const char *b, const char *c);
static char *identificador_python(const char *nombre);
static char *indentar(const char *texto);
static char *tipo_python(const char *tipo);
static ValorExpr valor(const char *codigo, const char *tipo, const char *dato);
static ValorExpr literal(const char *texto, const char *tipo);
static ValorExpr identificador(const char *nombre);
static ValorExpr operacion(const char *op, ValorExpr izquierda, ValorExpr derecha);
static ValorExpr asignacion(ValorExpr izquierda, const char *op, ValorExpr derecha);
static ValorExpr llamada(ValorExpr objetivo, const char *argumentos);
static void registrar_simbolo(const char *nombre, const char *tipo, const char *dato);
static const char *buscar_tipo(const char *nombre);
static void actualizar_valor(const char *nombre, const char *dato);
static void error_semantico(const char *mensaje);
static void guardar_tabla(void);
static void comenzar_metodo(const char *nombre);
static void terminar_metodo(void);
static char *crear_metodo(const char *modificadores, const char *tipo,
                          const char *nombre, const char *parametros,
                          const char *cuerpo, int constructor);
static int es_nombre_simple(const char *codigo);
static char *inicializar_arreglo(const char *tipo, char *codigo);
static char *crear_bucle(const char *inicio, const char *condicion,
                         const char *actualizacion, const char *cuerpo);
static char *quitar_breaks_switch(const char *cuerpo);
static void abrir_switch(const char *selector);
static char *crear_caso(char *etiquetas, const char *cuerpo);
static char *cerrar_switch(const char *casos);
static void abrir_ambito(void);
static void cerrar_ambito(void);
static void comenzar_clase(const char *nombre);
static char *crear_clase(const char *nombre, const char *base, const char *cuerpo);
static char *crear_programa(const char *clases);
static const char *excepcion_python(const char *tipo);
static ValorExpr agrupar(ValorExpr interior);
static ValorExpr incremento(ValorExpr objetivo, const char *signo, int prefijo);

%}

%code requires {
#ifndef VALOREXPR_DEFINIDO
#define VALOREXPR_DEFINIDO
typedef struct ValorExpr {
    char *codigo;
    char *tipo;
    char *valor;
    char *sentencia;     /* forma de sentencia de ++/-- (NULL si no aplica) */
    int esAsignacion;    /* asignación simple: dentro de ( ) necesita := */
} ValorExpr;
#endif
}

%locations
%error-verbose
%union {
    char *str;
    ValorExpr expr;
}

%token FIN 0 "fin de archivo"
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
%token PR_THIS "this" PR_THROW "throw" PR_THROWS "throws" PR_TRANSIENT "transient"
%token PR_TRY "try" PR_VOID "void" PR_VOLATILE "volatile" PR_WHILE "while"
%token PR_TRUE "true" PR_FALSE "false" PR_NULL "null" PR_VAR "var"
%token PR_YIELD "yield" PR_RECORD "record" PR_SEALED "sealed"
%token PR_PERMITS "permits" PR_NON_SEALED "non-sealed"
%token PR_MODULE "module" PR_REQUIRES "requires" PR_EXPORTS "exports"
%token PR_OPENS "opens" PR_PROVIDES "provides" PR_USES "uses" PR_WITH "with"
%token PR_TO "to" PR_TRANSITIVE "transitive" PR_OPEN "open"

%token <str> IDENTIFICADOR "identificador"
%token <str> TIPO_IDENTIFICADOR "tipo identificador"
%token <str> LIT_ENTERO "literal int" LIT_LONG "literal long"
%token <str> LIT_DOUBLE "literal double" LIT_FLOAT "literal float"
%token <str> LIT_CADENA "cadena" LIT_CARACTER "caracter"
%token PUNTOS3 "..." DOBLE_DOSPUNTOS "::" FLECHA "->"
%token IGUAL_IGUAL "==" DIFERENTE "!=" MENOR_IGUAL "<=" MAYOR_IGUAL ">="
%token Y_LOGICO "&&" O_LOGICO "||" INCREMENTO "++" DECREMENTO "--"
%token DESP_IZQ "<<" DESP_DER ">>" DESP_DER_SIN ">>>"
%token MAS_IGUAL "+=" MENOS_IGUAL "-=" POR_IGUAL "*=" DIV_IGUAL "/="
%token Y_IGUAL "&=" O_IGUAL "|=" XOR_IGUAL "^=" MOD_IGUAL "%="
%token DESP_IZQ_IGUAL "<<=" DESP_DER_IGUAL ">>=" DESP_DER_SIN_IGUAL ">>>="

%type <str> Programa Modificadores Miembros Miembro MiembroTipado Tipo TipoBase Dimensiones
%type <str> NombreTipo TamanosArray
%type <str> Parametros Parametro Declaradores Declarador Inicializador
%type <str> ListaInicializadores Bloque Sentencias Sentencia Declaracion
%type <str> TipoDeclaracion
%type <str> ContenidoSwitch CasosSwitch CasoSwitch CuerpoCaso Etiquetas Etiqueta TryRecursos
%type <str> Clases Clase Herencia ListaNombres Capturas Captura TiposExc Recursos ListaRecursos Recurso
%type <str> Argumentos ArgumentosOpc ActualizacionFor
%type <str> CondicionOpc
%type <expr> Expresion Primario Postfijo

%right '=' MAS_IGUAL MENOS_IGUAL POR_IGUAL DIV_IGUAL MOD_IGUAL
%right Y_IGUAL O_IGUAL XOR_IGUAL DESP_IZQ_IGUAL DESP_DER_IGUAL DESP_DER_SIN_IGUAL
%right '?' ':'
%left O_LOGICO
%left Y_LOGICO
%left '|'
%left '^'
%left '&'
%left IGUAL_IGUAL DIFERENTE
%left '<' '>' MENOR_IGUAL MAYOR_IGUAL
%left DESP_IZQ DESP_DER DESP_DER_SIN
%left '+' '-'
%left '*' '/' '%'
%nonassoc ARRAY_DIMENSION_BASE
%nonassoc EXPRESION_BASE
%nonassoc '.' '[' '(' INCREMENTO DECREMENTO
%nonassoc '!' '~' UMINUS UPLUS
%nonassoc SIN_ELSE
%nonassoc PR_ELSE

%start Programa

%%

Programa
    : PaqueteOpc Importaciones Clases { traduccion = crear_programa($3); }
    ;

PaqueteOpc
    : /* vacio */
    | PR_PACKAGE NombreImp ';'
    ;

Importaciones
    : /* vacio */
    | Importaciones PR_IMPORT NombreImp ';'
    | Importaciones PR_IMPORT NombreImp '.' '*' ';'
    | Importaciones PR_IMPORT PR_STATIC NombreImp ';'
    | Importaciones PR_IMPORT PR_STATIC NombreImp '.' '*' ';'
    ;

NombreImp
    : NombreTipo
    | NombreImp '.' NombreTipo
    ;

Clases
    : Clase                  { $$ = $1; }
    | Clases Clase           { $$ = formatear("%s\n%s", $1, $2); }
    ;

Clase
    : Modificadores PR_CLASS NombreTipo
      { comenzar_clase($3); }
      Herencia '{' Miembros '}'
      { $$ = crear_clase($3, $5, $7); }
    ;

Herencia
    : /* vacio */                          { $$ = strdup(""); }
    | PR_EXTENDS NombreTipo           { $$ = $2; }
    | PR_IMPLEMENTS ListaNombres      { $$ = strdup(""); }
    | PR_EXTENDS NombreTipo PR_IMPLEMENTS ListaNombres { $$ = $2; }
    ;

ListaNombres
    : NombreTipo
    | ListaNombres ',' NombreTipo
    ;

ThrowsOpc
    : /* vacio */
    | PR_THROWS ListaNombres
    ;

Modificadores
    : /* vacio */                 { $$ = strdup(""); }
    | Modificadores PR_PUBLIC   { $$ = unir($1, "public "); }
    | Modificadores PR_PRIVATE  { $$ = unir($1, "private "); }
    | Modificadores PR_PROTECTED { $$ = unir($1, "protected "); }
    | Modificadores PR_STATIC   { $$ = unir($1, "static "); }
    | Modificadores PR_FINAL    { $$ = unir($1, "final "); }
    ;

Miembros
    : /* vacio */                 { $$ = strdup(""); }
    | Miembros Miembro       { $$ = unir($1, $2); }
    ;

Miembro
    : ';'                    { $$ = strdup(""); }
    | Modificadores Tipo
      {
          strncpy(tipoDeclaracion, $2, sizeof(tipoDeclaracion) - 1);
          snprintf(modificadoresActuales, sizeof(modificadoresActuales), "%s", $1);
      }
      MiembroTipado { $$ = $4; }
    | error ';'              { yyerrok; $$ = strdup(""); }
    ;

MiembroTipado
    : Declaradores ';'       { $$ = unir($1, "\n"); }
    | IDENTIFICADOR '('
      { comenzar_metodo($1); }
      Parametros ')' ThrowsOpc Bloque
      {
          $$ = crear_metodo(modificadoresActuales, tipoDeclaracion,
                            $1, $4, $7, 0);
          terminar_metodo();
      }
    | TIPO_IDENTIFICADOR '('
      { comenzar_metodo($1); }
      Parametros ')' ThrowsOpc Bloque
      {
          $$ = crear_metodo(modificadoresActuales, tipoDeclaracion,
                            $1, $4, $7, 0);
          terminar_metodo();
      }
    | '('
      { comenzar_metodo(tipoDeclaracion); }
      Parametros ')' ThrowsOpc Bloque
      {
          if (strcmp(tipoDeclaracion, nombreClase) != 0)
              error_semantico(formatear("El constructor '%s' no coincide con la clase '%s'.",
                                        tipoDeclaracion, nombreClase));
          $$ = crear_metodo(modificadoresActuales, tipoDeclaracion,
                            tipoDeclaracion, $3, $6, 1);
          terminar_metodo();
      }
    ;

Tipo
    : TipoBase               { $$ = $1; }
    | TipoBase Dimensiones   { $$ = formatear("%s%s", $1, $2); }
    ;

TipoBase
    : PR_BYTE                { $$ = strdup("byte"); }
    | PR_SHORT               { $$ = strdup("short"); }
    | PR_INT                 { $$ = strdup("int"); }
    | PR_LONG                { $$ = strdup("long"); }
    | PR_CHAR                { $$ = strdup("char"); }
    | PR_FLOAT               { $$ = strdup("float"); }
    | PR_DOUBLE              { $$ = strdup("double"); }
    | PR_BOOLEAN             { $$ = strdup("boolean"); }
    | PR_VOID                { $$ = strdup("void"); }
    | TIPO_IDENTIFICADOR     { $$ = $1; }
    ;

NombreTipo
    : IDENTIFICADOR          { $$ = $1; }
    | TIPO_IDENTIFICADOR     { $$ = $1; }
    ;

Dimensiones
    : '[' ']'                { $$ = strdup("[]"); }
    | Dimensiones '[' ']'    { $$ = unir($1, "[]"); }
    ;

Parametros
    : /* vacio */                 { $$ = strdup(""); }
    | Parametro              { $$ = $1; }
    | Parametros ',' Parametro { $$ = formatear("%s, %s", $1, $3); }
    ;

Parametro
    : Modificadores Tipo IDENTIFICADOR
      {
          registrar_simbolo($3, $2, "<parámetro>");
          $$ = identificador_python($3);
      }
    | Modificadores Tipo PUNTOS3 IDENTIFICADOR
      {
          registrar_simbolo($4, $2, "<parámetro>");
          $$ = identificador_python($4);
      }
    ;

Declaradores
    : Declarador             { $$ = $1; }
    | Declaradores ',' Declarador { $$ = formatear("%s\n%s", $1, $3); }
    ;

Declarador
    : IDENTIFICADOR
      {
          registrar_simbolo($1, tipoDeclaracion, "None");
          $$ = formatear("%s = None", identificador_python($1));
      }
    | IDENTIFICADOR '=' Inicializador
      {
          registrar_simbolo($1, tipoDeclaracion, $3);
          $$ = formatear("%s = %s", identificador_python($1), $3);
      }
    ;

Inicializador
    : Expresion               { $$ = $1.codigo; }
    | '{' '}'                 { $$ = strdup("[]"); }
    | '{' ListaInicializadores '}' { $$ = formatear("[%s]", $2); }
    | '{' ListaInicializadores ',' '}' { $$ = formatear("[%s]", $2); }
    ;

ListaInicializadores
    : Inicializador           { $$ = $1; }
    | ListaInicializadores ',' Inicializador
      { $$ = formatear("%s, %s", $1, $3); }
    ;

Bloque
    : '{' AbrirAmbito Sentencias '}' { cerrar_ambito(); $$ = $3; }
    ;

AbrirAmbito
    : /* vacio */                  { abrir_ambito(); }
    ;

Sentencias
    : /* vacio */                  { $$ = strdup(""); }
    | Sentencias Sentencia    { $$ = unir3($1, "\n", $2); }
    ;

Sentencia
    : Bloque                  { $$ = $1; }
    | Declaracion ';'         { $$ = $1; }
    | Expresion ';'           { $$ = $1.sentencia ? $1.sentencia : $1.codigo; }
    | PR_THROW Expresion ';'  { $$ = formatear("raise %s", $2.codigo); }
    | ';'                     { $$ = strdup("pass"); }
    | PR_RETURN ';'           { $$ = strdup("return"); }
    | PR_RETURN Expresion ';' { $$ = formatear("return %s", $2.codigo); }
    | PR_BREAK ';'            { $$ = strdup("break"); }
    | PR_CONTINUE ';'         { $$ = strdup("continue"); }
    | PR_IF '(' Expresion ')' Sentencia %prec SIN_ELSE
      { $$ = formatear("if %s:\n%s", $3.codigo, indentar($5)); }
    | PR_IF '(' Expresion ')' Sentencia PR_ELSE Sentencia
      { $$ = formatear("if %s:\n%s\nelse:\n%s", $3.codigo, indentar($5), indentar($7)); }
    | PR_WHILE '(' Expresion ')' Sentencia
      { $$ = formatear("while %s:\n%s", $3.codigo, indentar($5)); }
    | PR_DO Sentencia PR_WHILE '(' Expresion ')' ';'
      { $$ = formatear("while True:\n%s\n    if not (%s):\n        break", indentar($2), $5.codigo); }
    | PR_FOR '(' AbrirAmbito Tipo IDENTIFICADOR '=' Expresion ';'
      { registrar_simbolo($5, $4, $7.valor); }
      CondicionOpc ';' ActualizacionFor ')' Sentencia
      {
          cerrar_ambito();
          $$ = crear_bucle(formatear("%s = %s", identificador_python($5), $7.codigo),
                           $10, $12, $14);
      }
    | PR_FOR '(' AbrirAmbito Tipo IDENTIFICADOR ';'
      { registrar_simbolo($5, $4, "None"); }
      CondicionOpc ';' ActualizacionFor ')' Sentencia
      {
          cerrar_ambito();
          $$ = crear_bucle(formatear("%s = None", identificador_python($5)),
                           $8, $10, $12);
      }
    | PR_FOR '(' AbrirAmbito Tipo IDENTIFICADOR ':' Expresion ')'
      {
          /* un contador declarado antes del for (ver control/bucles.py) ya existe */
          if (strncmp($7.codigo, "nativoRango", 11) != 0 ||
              strcmp(buscar_tipo($5), "desconocido") == 0)
              registrar_simbolo($5, $4, "<iteración>");
      }
      Sentencia
      {
          cerrar_ambito();
          $$ = formatear("for %s in %s:\n%s",
                         identificador_python($5), $7.codigo, indentar($10));
      }
    | PR_FOR '(' AbrirAmbito Expresion ';' CondicionOpc ';' ActualizacionFor ')' Sentencia
      { cerrar_ambito(); $$ = crear_bucle($4.codigo, $6, $8, $10); }
    | PR_FOR '(' AbrirAmbito ';' CondicionOpc ';' ActualizacionFor ')' Sentencia
      { cerrar_ambito(); $$ = crear_bucle("", $5, $7, $9); }
    | PR_TRY Bloque Capturas
      { $$ = formatear("try:\n%s%s", indentar($2), $3); }
    | PR_TRY Bloque Capturas PR_FINALLY Bloque
      { $$ = formatear("try:\n%s%s\nfinally:\n%s", indentar($2), $3, indentar($5)); }
    | PR_TRY Bloque PR_FINALLY Bloque
      { $$ = formatear("try:\n%s\nfinally:\n%s", indentar($2), indentar($4)); }
    | TryRecursos             { $$ = $1; }
    | TryRecursos Capturas
      { $$ = formatear("try:\n%s%s", indentar($1), $2); }
    | TryRecursos Capturas PR_FINALLY Bloque
      { $$ = formatear("try:\n%s%s\nfinally:\n%s", indentar($1), $2, indentar($4)); }
    | TryRecursos PR_FINALLY Bloque
      { $$ = formatear("try:\n%s\nfinally:\n%s", indentar($1), indentar($3)); }
    | PR_SWITCH '(' Expresion ')' '{'
      { abrir_switch($3.codigo); abrir_ambito(); }
      ContenidoSwitch '}'
      { cerrar_ambito(); $$ = cerrar_switch($7); }
    | error ';'               { yyerrok; $$ = strdup("pass"); }
    ;

TryRecursos
    : PR_TRY '(' AbrirAmbito Recursos ')' Bloque
      { cerrar_ambito(); $$ = formatear("with %s:\n%s", $4, indentar($6)); }
    ;

Capturas
    : Captura                 { $$ = $1; }
    | Capturas Captura        { $$ = unir($1, $2); }
    ;

Captura
    : PR_CATCH '(' AbrirAmbito TiposExc IDENTIFICADOR ')'
      { registrar_simbolo($5, "Exception", "<excepción>"); }
      Bloque
      {
          cerrar_ambito();
          $$ = formatear(strchr($4, ',') ? "\nexcept (%s) as %s:\n%s" : "\nexcept %s as %s:\n%s",
                         $4, identificador_python($5), indentar($8));
      }
    ;

TiposExc
    : NombreTipo              { $$ = strdup(excepcion_python($1)); }
    | TiposExc '|' NombreTipo { $$ = formatear("%s, %s", $1, excepcion_python($3)); }
    ;

Recursos
    : ListaRecursos           { $$ = $1; }
    | ListaRecursos ';'       { $$ = $1; }
    ;

ListaRecursos
    : Recurso                 { $$ = $1; }
    | ListaRecursos ';' Recurso { $$ = formatear("%s, %s", $1, $3); }
    ;

Recurso
    : Tipo IDENTIFICADOR '=' Expresion
      {
          registrar_simbolo($2, $1, $4.valor);
          $$ = formatear("%s as %s", $4.codigo, identificador_python($2));
      }
    ;

Declaracion
    : TipoDeclaracion Declaradores { $$ = $2; }
    ;

TipoDeclaracion
    : Tipo
      {
          strncpy(tipoDeclaracion, $1, sizeof(tipoDeclaracion) - 1);
          $$ = $1;
      }
    | PR_FINAL Tipo
      {
          strncpy(tipoDeclaracion, $2, sizeof(tipoDeclaracion) - 1);
          $$ = $2;
      }
    ;

CondicionOpc
    : /* vacio */                  { $$ = strdup("True"); }
    | Expresion               { $$ = $1.codigo; }
    ;

ActualizacionFor
    : /* vacio */                  { $$ = strdup(""); }
    | Expresion               { $$ = $1.sentencia ? $1.sentencia : $1.codigo; }
    ;

CasosSwitch
    : /* vacio */                  { $$ = strdup(""); }
    | CasosSwitch CasoSwitch  { $$ = unir($1, $2); }
    ;

ContenidoSwitch
    : CasosSwitch             { $$ = $1; }
    | CasosSwitch Etiquetas   { $$ = unir($1, crear_caso($2, "")); }
    ;

CasoSwitch
    : Etiquetas CuerpoCaso    { $$ = crear_caso($1, $2); }
    ;

CuerpoCaso
    : Sentencia               { $$ = $1; }
    | CuerpoCaso Sentencia    { $$ = unir3($1, "\n", $2); }
    ;

/* una etiqueta por línea: case 1: case 2: comparten el cuerpo */
Etiquetas
    : Etiqueta                { $$ = $1; }
    | Etiquetas Etiqueta      { $$ = unir3($1, "\n", $2); }
    ;

Etiqueta
    : PR_CASE Expresion ':'   { $$ = $2.codigo; }
    | PR_DEFAULT ':'          { $$ = strdup("_"); }
    ;

Expresion
    : Postfijo %prec EXPRESION_BASE { $$ = $1; }
    | INCREMENTO Postfijo %prec UPLUS { $$ = incremento($2, "+", 1); }
    | DECREMENTO Postfijo %prec UPLUS { $$ = incremento($2, "-", 1); }
    | Expresion '+' Expresion { $$ = operacion("+", $1, $3); }
    | Expresion '-' Expresion { $$ = operacion("-", $1, $3); }
    | Expresion '*' Expresion { $$ = operacion("*", $1, $3); }
    | Expresion '/' Expresion { $$ = operacion("/", $1, $3); }
    | Expresion '%' Expresion { $$ = operacion("%", $1, $3); }
    | Expresion IGUAL_IGUAL Expresion { $$ = operacion("==", $1, $3); }
    | Expresion DIFERENTE Expresion { $$ = operacion("!=", $1, $3); }
    | Expresion '<' Expresion { $$ = operacion("<", $1, $3); }
    | Expresion '>' Expresion { $$ = operacion(">", $1, $3); }
    | Expresion MENOR_IGUAL Expresion { $$ = operacion("<=", $1, $3); }
    | Expresion MAYOR_IGUAL Expresion { $$ = operacion(">=", $1, $3); }
    | Expresion Y_LOGICO Expresion { $$ = operacion("&&", $1, $3); }
    | Expresion O_LOGICO Expresion { $$ = operacion("||", $1, $3); }
    | Expresion '&' Expresion { $$ = operacion("&", $1, $3); }
    | Expresion '|' Expresion { $$ = operacion("|", $1, $3); }
    | Expresion '^' Expresion { $$ = operacion("^", $1, $3); }
    | Expresion DESP_IZQ Expresion { $$ = operacion("<<", $1, $3); }
    | Expresion DESP_DER Expresion { $$ = operacion(">>", $1, $3); }
    | Expresion DESP_DER_SIN Expresion { $$ = operacion(">>", $1, $3); }
    | Expresion '=' Expresion { $$ = asignacion($1, "=", $3); }
    | Expresion MAS_IGUAL Expresion { $$ = asignacion($1, "+=", $3); }
    | Expresion MENOS_IGUAL Expresion { $$ = asignacion($1, "-=", $3); }
    | Expresion POR_IGUAL Expresion { $$ = asignacion($1, "*=", $3); }
    | Expresion DIV_IGUAL Expresion { $$ = asignacion($1, "/=", $3); }
    | Expresion MOD_IGUAL Expresion { $$ = asignacion($1, "%=", $3); }
    | Expresion Y_IGUAL Expresion { $$ = asignacion($1, "&=", $3); }
    | Expresion O_IGUAL Expresion { $$ = asignacion($1, "|=", $3); }
    | Expresion XOR_IGUAL Expresion { $$ = asignacion($1, "^=", $3); }
    | Expresion DESP_IZQ_IGUAL Expresion { $$ = asignacion($1, "<<=", $3); }
    | Expresion DESP_DER_IGUAL Expresion { $$ = asignacion($1, ">>=", $3); }
    | Expresion DESP_DER_SIN_IGUAL Expresion { $$ = asignacion($1, ">>=", $3); }
    | Expresion '?' Expresion ':' Expresion
      { $$ = valor(formatear("%s if %s else %s", $3.codigo, $1.codigo, $5.codigo), $3.tipo, $3.valor); }
    | '!' Expresion %prec '!' { $$ = valor(formatear("not %s", $2.codigo), "boolean", ""); }
    | '-' Expresion %prec UMINUS { $$ = valor(formatear("-%s", $2.codigo), $2.tipo, ""); }
    | '+' Expresion %prec UPLUS { $$ = valor(formatear("+%s", $2.codigo), $2.tipo, ""); }
    | '~' Expresion %prec '~' { $$ = valor(formatear("~%s", $2.codigo), $2.tipo, ""); }
    ;

Primario
    : IDENTIFICADOR           { $$ = identificador($1); }
    | LIT_ENTERO              { $$ = literal($1, "int"); }
    | LIT_LONG                { $$ = literal($1, "long"); }
    | LIT_FLOAT               { $$ = literal($1, "float"); }
    | LIT_DOUBLE              { $$ = literal($1, "double"); }
    | LIT_CADENA              { $$ = literal($1, "String"); }
    | LIT_CARACTER            { $$ = literal($1, "char"); }
    | PR_TRUE                 { $$ = valor("True", "boolean", "true"); }
    | PR_FALSE                { $$ = valor("False", "boolean", "false"); }
    | PR_NULL                 { $$ = valor("None", "null", "None"); }
    | PR_THIS                 { $$ = valor("self", nombreClase, ""); }
    | PR_SUPER                { $$ = valor("super()", "super", ""); }
    | TIPO_IDENTIFICADOR '.' IDENTIFICADOR
      { $$ = valor(formatear("%s.%s", identificador_python($1), identificador_python($3)),
                   "desconocido", ""); }
    | '(' Expresion ')'       { $$ = agrupar($2); }
    | '(' Tipo ')' Expresion %prec UPLUS
      {
          const char *tipo = strcmp($2, "float") == 0 || strcmp($2, "double") == 0
              ? "float" : (strcmp($2, "int") == 0 || strcmp($2, "long") == 0
                  ? "int" : tipo_python($2));
          if (strcmp(tipo, $2) == 0 && strcmp(tipo, "int") != 0 && strcmp(tipo, "float") != 0)
              $$ = valor($4.codigo, $2, "");  /* casting a una clase: no existe en Python */
          else
              $$ = valor(formatear("%s(%s)", tipo, $4.codigo), $2, "");
      }
    | PR_NEW Tipo '(' ArgumentosOpc ')'
      {
          if (strcmp($2, "Scanner") == 0)
              $$ = valor("sys.stdin", $2, "");
          else
              $$ = valor(formatear("%s(%s)", tipo_python($2), $4), $2, "");
      }
    | PR_NEW TipoBase TamanosArray
      { $$ = valor(inicializar_arreglo($2, $3), formatear("%s[]", $2), ""); }
    ;

TamanosArray
    : '[' Expresion ']' %prec ARRAY_DIMENSION_BASE
      { $$ = formatear("[None] * (%s)", $2.codigo); }
    | '[' Expresion ']' TamanosArray
      { $$ = formatear("[%s for _ in range(%s)]", $4, $2.codigo); }
    ;

Postfijo
    : Primario                { $$ = $1; }
    | Postfijo '.' IDENTIFICADOR
      {
          if (strcmp($3, "length") == 0)
              $$ = valor(formatear("len(%s)", $1.codigo), "int", "");
          else if (strcmp($1.tipo, "Scanner") == 0 &&
                   strcmp($3, "nextLine") == 0)
              $$ = valor("Scanner.nextLine", "llamada", "");
          else if (strcmp($1.tipo, "Scanner") == 0 &&
                   (strcmp($3, "nextInt") == 0 || strcmp($3, "nextLong") == 0 ||
                    strcmp($3, "nextFloat") == 0 || strcmp($3, "nextDouble") == 0))
              $$ = valor(formatear("Scanner.%s", $3), "llamada", "");
          else
              $$ = valor(formatear("%s.%s", $1.codigo, identificador_python($3)),
                         "desconocido", "");
      }
    | Postfijo '[' Expresion ']'
      { $$ = valor(formatear("%s[%s]", $1.codigo, $3.codigo), "desconocido", ""); }
    | Postfijo '(' ArgumentosOpc ')'
      { $$ = llamada($1, $3); }
    | Postfijo INCREMENTO     { $$ = incremento($1, "+", 0); }
    | Postfijo DECREMENTO     { $$ = incremento($1, "-", 0); }
    ;

ArgumentosOpc
    : /* vacio */                  { $$ = strdup(""); }
    | Argumentos              { $$ = $1; }
    ;

Argumentos
    : Expresion               { $$ = $1.codigo; }
    | Argumentos ',' Expresion { $$ = formatear("%s, %s", $1, $3.codigo); }
    ;

%%

static char *formatear(const char *formato, ...) {
    va_list argumentos;
    va_start(argumentos, formato);
    va_list copia;
    va_copy(copia, argumentos);
    int longitud = vsnprintf(NULL, 0, formato, copia);
    va_end(copia);
    char *salida = (char *)malloc((size_t)longitud + 1);
    if (salida != NULL) vsnprintf(salida, (size_t)longitud + 1, formato, argumentos);
    va_end(argumentos);
    return salida ? salida : strdup("");
}

static char *unir(const char *a, const char *b) {
    return formatear("%s%s", a ? a : "", b ? b : "");
}

static char *identificador_python(const char *nombre) {
    char *salida = strdup(nombre ? nombre : "");
    char *caracter;
    for (caracter = salida; *caracter; ++caracter)
        if (*caracter == '$') *caracter = '_';
    return salida;
}

static char *unir3(const char *a, const char *b, const char *c) {
    return formatear("%s%s%s", a ? a : "", b ? b : "", c ? c : "");
}

static char *indentar(const char *texto) {
    const char *caracter;
    if (texto == NULL || *texto == '\0') return strdup("    pass");
    size_t largo = strlen(texto);
    size_t lineas = 1;
    for (caracter = texto; *caracter; ++caracter)
        if (*caracter == '\n') lineas++;
    if (lineas > (SIZE_MAX - largo - 1) / 4) return strdup("    pass");
    char *salida = (char *)malloc(largo + lineas * 4 + 1);
    if (salida == NULL) return strdup("    pass");
    char *destino = salida;
    const char *origen = texto;
    int inicio = 1;
    while (*origen) {
        if (inicio) {
            memcpy(destino, "    ", 4);
            destino += 4;
            inicio = 0;
        }
        *destino++ = *origen++;
        if (origen[-1] == '\n') inicio = 1;
    }
    *destino = '\0';
    return salida;
}

/* Quita el break del propio switch; los de ciclos internos llevan sangría. */
static char *quitar_breaks_switch(const char *cuerpo) {
    char *salida = strdup("");
    const char *linea = cuerpo ? cuerpo : "";
    while (*linea) {
        size_t largo = strcspn(linea, "\n");
        if (largo > 0 && !(largo == 5 && strncmp(linea, "break", 5) == 0))
            salida = formatear("%s%s%.*s", salida, *salida ? "\n" : "", (int)largo, linea);
        linea += largo + (linea[largo] == '\n');
    }
    return salida;
}

static void abrir_switch(const char *selector) {
    if (switchesAbiertos < MAX_SWITCH) {
        switches[switchesAbiertos].selector = strdup(selector);
        switches[switchesAbiertos].omision = NULL;
    } else {
        error_semantico("Demasiados switch anidados.");
    }
    switchesAbiertos++;
}

/* En Python un nombre suelto captura el valor en vez de compararlo. */
static int es_patron(const char *etiqueta) {
    return isdigit((unsigned char)*etiqueta) || strchr("-'\"", *etiqueta) != NULL ||
           strchr(etiqueta, '.') != NULL;
}

static char *crear_caso(char *etiquetas, const char *cuerpo) {
    char *e;
    if (switchesAbiertos > MAX_SWITCH) return strdup("");
    const char *selector = switches[switchesAbiertos - 1].selector;
    char *patrones = strdup(""), *comparaciones = strdup("");
    int todosPatrones = 1, esOmision = 0;
    for (e = strtok(etiquetas, "\n"); e != NULL; e = strtok(NULL, "\n")) {
        if (strcmp(e, "_") == 0) esOmision = 1;
        if (!es_patron(e)) todosPatrones = 0;
        patrones = formatear("%s%s%s", patrones, *patrones ? " | " : "", e);
        comparaciones = formatear("%s%s%s == %s", comparaciones,
                                  *comparaciones ? " or " : "", selector, e);
    }
    char *bloque = indentar(quitar_breaks_switch(cuerpo));
    if (esOmision) {                 /* Python exige que case _ sea el último */
        switches[switchesAbiertos - 1].omision = formatear("\ncase _:\n%s", bloque);
        return strdup("");
    }
    if (todosPatrones) return formatear("\ncase %s:\n%s", patrones, bloque);
    return formatear("\ncase _ if %s:\n%s", comparaciones, bloque);
}

static char *cerrar_switch(const char *casos) {
    if (--switchesAbiertos >= MAX_SWITCH) return strdup("pass");
    const char *omision = switches[switchesAbiertos].omision;
    const char *selector = switches[switchesAbiertos].selector;
    char *ramas = unir(casos, omision);
    if (*ramas == '\0') return strdup(selector);     /* switch vacío */
    return formatear("match %s:\n%s", selector, indentar(ramas + 1));
}

static char *tipo_python(const char *tipo) {
    if (tipo == NULL) return "object";
    if (strcmp(tipo, "byte") == 0 || strcmp(tipo, "short") == 0 ||
        strcmp(tipo, "int") == 0 || strcmp(tipo, "long") == 0) return "int";
    if (strcmp(tipo, "float") == 0 || strcmp(tipo, "double") == 0) return "float";
    if (strcmp(tipo, "boolean") == 0) return "bool";
    if (strcmp(tipo, "char") == 0 || strcmp(tipo, "String") == 0) return "str";
    if (strcmp(tipo, "void") == 0) return "";
    if (strcmp(tipo, "Scanner") == 0) return "Scanner";
    return (char *)tipo;
}

static ValorExpr valor(const char *codigo, const char *tipo, const char *dato) {
    ValorExpr salida;
    salida.codigo = strdup(codigo ? codigo : "");
    salida.tipo = strdup(tipo ? tipo : "desconocido");
    salida.valor = strdup(dato ? dato : "");
    salida.sentencia = NULL;
    salida.esAsignacion = 0;
    return salida;
}

static ValorExpr literal(const char *texto, const char *tipo) {
    char *codigo = strdup(texto ? texto : "");
    size_t largo = strlen(codigo);
    const char *sufijos = strcmp(tipo, "int") == 0 || strcmp(tipo, "long") == 0 ? "lL"
        : strcmp(tipo, "float") == 0 || strcmp(tipo, "double") == 0 ? "fFdD" : "";
    if (largo > 0 && strchr(sufijos, codigo[largo - 1]) != NULL)
        codigo[largo - 1] = '\0';
    if (*sufijos == 'f' && strpbrk(codigo, "xX") != NULL) {     /* 0x1p10 */
        codigo = formatear("%.17g", strtod(codigo, NULL));
        if (strpbrk(codigo, ".en") == NULL) codigo = unir(codigo, ".0");
        return valor(codigo, tipo, codigo);
    }
    if ((strcmp(tipo, "int") == 0 || strcmp(tipo, "long") == 0) &&
        codigo[0] == '0' && codigo[1] >= '0' && codigo[1] <= '7' &&
        strchr(codigo, '_') == NULL) {
        char *fin = NULL;
        long long octal = strtoll(codigo, &fin, 0);
        if (fin != codigo && *fin == '\0')
            snprintf(codigo, largo + 1, "%lld", octal);
    }
    return valor(codigo, tipo, codigo);
}

/* Los campos y lo declarado en los bloques abiertos del método actual. */
static int es_visible(const SimboloSemantico *simbolo) {
    return simbolo->visible && (strcmp(simbolo->ambito, ambitoActual) == 0 ||
                                strncmp(simbolo->ambito, "<campos", 7) == 0);
}

static const char *buscar_tipo(const char *nombre) {
    int i;
    char *nombreNormalizado = identificador_python(nombre);
    for (i = cantidadSimbolos - 1; i >= 0; --i) {
        if (!es_visible(&simbolos[i])) continue;
        char *normalizado = identificador_python(simbolos[i].nombre);
        int coincide = strcmp(normalizado, nombreNormalizado) == 0;
        free(normalizado);
        if (coincide) {
            free(nombreNormalizado);
            return simbolos[i].tipo;
        }
    }
    free(nombreNormalizado);
    return "desconocido";
}

static ValorExpr identificador(const char *nombre) {
    return valor(identificador_python(nombre), buscar_tipo(nombre), "");
}

static int tipos_compatibles(const char *esperado, const char *recibido) {
    if (strcmp(esperado, recibido) == 0 || strcmp(recibido, "desconocido") == 0 ||
        strcmp(recibido, "null") == 0) return 1;
    int esperadoNumerico = strstr(" byte short int long float double ", formatear(" %s ", esperado)) != NULL;
    int recibidoNumerico = strstr(" byte short int long float double ", formatear(" %s ", recibido)) != NULL;
    return esperadoNumerico && recibidoNumerico;
}

static void escribir_error(const char *tipo, const char *mensaje) {
    if (archivoErrores != NULL)
        fprintf(archivoErrores, "%s\t%d\t%d\t%s\n", tipo,
                yylloc.first_line, yylloc.first_column, mensaje);
    erroresSemanticos++;
}

static void error_semantico(const char *mensaje) {
    escribir_error("Semántico", mensaje);
}

static void registrar_simbolo(const char *nombre, const char *tipo, const char *dato) {
    int i;
    for (i = cantidadSimbolos - 1; i >= 0; --i) {
        if (simbolos[i].visible && strcmp(simbolos[i].nombre, nombre) == 0 &&
            strcmp(simbolos[i].ambito, ambitoActual) == 0) {
            error_semantico(formatear("El identificador '%s' ya fue declarado en este ámbito.", nombre));
            strncpy(simbolos[i].valor, dato ? dato : "", sizeof(simbolos[i].valor) - 1);
            return;
        }
    }
    if (cantidadSimbolos >= MAX_SIMBOLOS) {
        error_semantico("Se excedió el límite de identificadores.");
        return;
    }
    SimboloSemantico *simbolo = &simbolos[cantidadSimbolos++];
    snprintf(simbolo->nombre, sizeof(simbolo->nombre), "%s", nombre);
    snprintf(simbolo->tipo, sizeof(simbolo->tipo), "%s", tipo ? tipo : "desconocido");
    snprintf(simbolo->valor, sizeof(simbolo->valor), "%s", dato ? dato : "");
    snprintf(simbolo->ambito, sizeof(simbolo->ambito), "%s", ambitoActual);
    simbolo->nivel = nivelBloque;
    simbolo->visible = 1;
    simbolo->linea = yylloc.first_line;
}

static void actualizar_valor(const char *nombre, const char *dato) {
    int i;
    for (i = cantidadSimbolos - 1; i >= 0; --i) {
        if (!es_visible(&simbolos[i])) continue;
        char *normalizado = identificador_python(simbolos[i].nombre);
        int coincide = strcmp(normalizado, nombre) == 0;
        free(normalizado);
        if (coincide) {
            snprintf(simbolos[i].valor, sizeof(simbolos[i].valor), "%s", dato ? dato : "");
            return;
        }
    }
}

/* El operando de una concatenación. */
static char *como_texto(ValorExpr operando) {
    if (strcmp(operando.tipo, "String") == 0 || strcmp(operando.tipo, "char") == 0)
        return operando.codigo;
    return formatear("str(%s)", operando.codigo);
}

static ValorExpr operacion(const char *op, ValorExpr izquierda, ValorExpr derecha) {
    const char *tipo = "desconocido";
    if (strcmp(op, "==") == 0 || strcmp(op, "!=") == 0 || strcmp(op, "<") == 0 ||
        strcmp(op, ">") == 0 || strcmp(op, "<=") == 0 || strcmp(op, ">=") == 0 ||
        strcmp(op, "&&") == 0 || strcmp(op, "||") == 0) {
        tipo = "boolean";
    } else if (strcmp(op, "+") == 0 &&
               (strcmp(izquierda.tipo, "String") == 0 || strcmp(derecha.tipo, "String") == 0)) {
        tipo = "String";
    } else if (strcmp(izquierda.tipo, "double") == 0 || strcmp(derecha.tipo, "double") == 0) {
        tipo = "double";
    } else if (strcmp(izquierda.tipo, "float") == 0 || strcmp(derecha.tipo, "float") == 0) {
        tipo = "float";
    } else if (strcmp(izquierda.tipo, "int") == 0 && strcmp(derecha.tipo, "int") == 0) {
        tipo = "int";
    }
    const char *opPython = op;
    if (strcmp(op, "&&") == 0) opPython = "and";
    if (strcmp(op, "||") == 0) opPython = "or";
    if (strcmp(op, "/") == 0 && strcmp(tipo, "int") == 0) opPython = "//";
    char *codigo;
    if (strcmp(op, "+") == 0 && strcmp(tipo, "String") == 0)
        codigo = formatear("%s + %s", como_texto(izquierda), como_texto(derecha));
    else
        codigo = formatear("%s %s %s", izquierda.codigo, opPython, derecha.codigo);
    return valor(codigo, tipo, codigo);
}

static int es_nombre_simple(const char *codigo) {
    const unsigned char *c;
    if (codigo == NULL || *codigo == '\0') return 0;
    for (c = (const unsigned char *)codigo; *c; ++c)
        if (!isalnum(*c) && *c != '_' && *c < 0x80) return 0;
    return 1;
}

/* Como en Java, los arreglos numéricos nacen en cero y los booleanos en false. */
static char *inicializar_arreglo(const char *tipo, char *codigo) {
    const char *python = tipo_python(tipo);
    const char *inicial = strcmp(python, "int") == 0 ? "0"
        : strcmp(python, "float") == 0 ? "0.0"
        : strcmp(python, "bool") == 0 ? "False" : NULL;
    char *hueco = strstr(codigo, "[None]");
    if (inicial == NULL || hueco == NULL) return codigo;
    return formatear("%.*s[%s]%s", (int)(hueco - codigo), codigo, inicial, hueco + 6);
}

static ValorExpr agrupar(ValorExpr interior) {
    if (interior.esAsignacion)       /* (linea = br.readLine()) != null */
        return valor(interior.valor, interior.tipo, "");
    return valor(formatear("(%s)", interior.codigo), interior.tipo, interior.valor);
}

/* x++ como sentencia es "x += 1"; solo dentro de otra expresión hace falta :=,
   que Python admite únicamente con nombres simples. */
static ValorExpr incremento(ValorExpr objetivo, const char *signo, int prefijo) {
    const char *contrario = strcmp(signo, "+") == 0 ? "-" : "+";
    char *codigo;
    if (strcmp(objetivo.tipo, "int") == 0 || strcmp(objetivo.tipo, "long") == 0 || prefijo)
        actualizar_valor(objetivo.codigo, strcmp(signo, "+") == 0 ? "<incrementado>" : "<decrementado>");
    if (prefijo)
        codigo = formatear("(%s := %s %s 1)", objetivo.codigo, objetivo.codigo, signo);
    else
        codigo = formatear("((%s := %s %s 1) %s 1)", objetivo.codigo, objetivo.codigo, signo, contrario);
    ValorExpr salida = valor(codigo, objetivo.tipo, "");
    salida.sentencia = formatear("%s %s= 1", objetivo.codigo, signo);
    return salida;
}

static ValorExpr asignacion(ValorExpr izquierda, const char *op, ValorExpr derecha) {
    const char *tipoIzquierdo = buscar_tipo(izquierda.codigo);
    const char *opPython = op;
    int concatena = strcmp(op, "+=") == 0 && strcmp(tipoIzquierdo, "String") == 0;
    if (!concatena && strcmp(tipoIzquierdo, "desconocido") != 0 &&
        !tipos_compatibles(tipoIzquierdo, derecha.tipo)) {
        error_semantico(formatear("No se puede asignar un valor de tipo '%s' a '%s' (%s).",
                                  derecha.tipo, izquierda.codigo, tipoIzquierdo));
    }
    if (strcmp(op, "=") == 0) actualizar_valor(izquierda.codigo, derecha.valor);
    if (strcmp(op, "/=") == 0 &&
        (strcmp(tipoIzquierdo, "int") == 0 || strcmp(tipoIzquierdo, "long") == 0))
        opPython = "//=";
    char *codigo;
    if (concatena)
        codigo = formatear("%s += %s", izquierda.codigo, como_texto(derecha));
    else
        codigo = formatear("%s %s %s", izquierda.codigo, opPython, derecha.codigo);
    ValorExpr salida = valor(codigo, tipoIzquierdo, derecha.valor);
    if (strcmp(op, "=") == 0 && es_nombre_simple(izquierda.codigo)) {
        salida.esAsignacion = 1;
        salida.sentencia = salida.codigo;
        salida.valor = strdup(formatear("(%s := %s)", izquierda.codigo, derecha.codigo));
    }
    return salida;
}

static ValorExpr llamada(ValorExpr objetivo, const char *argumentos) {
    const char *nombre = objetivo.codigo;
    if (strcmp(nombre, "System.out.println") == 0 ||
        strcmp(nombre, "System.out.print") == 0 ||
        strcmp(nombre, "System.out.printf") == 0 ||
        strcmp(nombre, "System.err.println") == 0 ||
        strcmp(nombre, "System.err.print") == 0 ||
        strcmp(nombre, "System.err.printf") == 0) {
        return valor(formatear("print(%s)", argumentos), "void", "");
    }
    if (strcmp(nombre, "super()") == 0)
        return valor(formatear("super().__init__(%s)", argumentos), "void", "");
    if (strncmp(nombre, "len(", 4) == 0 && *argumentos == '\0' &&
        nombre[strlen(nombre) - 1] == ')')
        return valor(nombre, "int", "");   /* s.length() */
    if (strcmp(nombre, "String.valueOf") == 0)
        return valor(formatear("str(%s)", argumentos), "String", "");
    {
        size_t total = strlen(nombre);
        if (total > 11 && strcmp(nombre + total - 11, ".getMessage") == 0 && *argumentos == '\0')
            return valor(formatear("str(%.*s)", (int)(total - 11), nombre), "String", "");
        if (total > 16 && strcmp(nombre + total - 16, ".printStackTrace") == 0 && *argumentos == '\0')
            return valor(formatear("traceback.print_exception(%.*s)", (int)(total - 16), nombre), "void", "");
    }
    if (strstr(nombre, ".equals") != NULL) {
        char receptor[512];
        size_t largo = (size_t)(strstr(nombre, ".equals") - nombre);
        if (largo >= sizeof(receptor)) largo = sizeof(receptor) - 1;
        memcpy(receptor, nombre, largo);
        receptor[largo] = '\0';
        return valor(formatear("%s == %s", receptor, argumentos), "boolean", "");
    }
    if (strcmp(nombre, "Scanner.nextInt") == 0 ||
        strcmp(nombre, "Scanner.nextLong") == 0) {
        return valor("int(sys.stdin.readline())", "int", "");
    }
    if (strcmp(nombre, "Scanner.nextLine") == 0)
        return valor("sys.stdin.readline().rstrip('\\n')", "String", "");
    if (strcmp(nombre, "Scanner.nextFloat") == 0 ||
        strcmp(nombre, "Scanner.nextDouble") == 0) {
        return valor("float(sys.stdin.readline())", "float", "");
    }
    return valor(formatear("%s(%s)", nombre, argumentos), "desconocido", "");
}

static char *crear_metodo(const char *modificadores, const char *tipo,
                          const char *nombre, const char *parametros,
                          const char *cuerpo, int constructor) {
    const char *nombrePython = constructor ? "__init__" : identificador_python(nombre);
    (void)tipo;
    int esEstatico = strstr(modificadores, "static") != NULL;
    if (!constructor && esEstatico && strcmp(nombre, "main") == 0) {
        tieneMainEstatico = 1;
        if (clasePrincipal[0] == '\0')
            snprintf(clasePrincipal, sizeof(clasePrincipal), "%s", identificador_python(nombreClase));
    }
    char *args = strdup(parametros ? parametros : "");
    if (!esEstatico) {
        args = *args ? formatear("self, %s", args) : strdup("self");
    }
    return formatear("%sdef %s(%s):\n%s\n",
                     esEstatico && !constructor ? "@staticmethod\n" : "",
                     nombrePython, args, indentar(cuerpo));
}

static char *crear_bucle(const char *inicio, const char *condicion,
                         const char *actualizacion, const char *cuerpo) {
    return formatear("%s%swhile %s:\n%s\n",
                     inicio && *inicio ? formatear("%s\n", inicio) : "",
                     "", condicion && *condicion ? condicion : "True",
                     indentar(unir3(cuerpo, actualizacion && *actualizacion ? "\n" : "",
                                    actualizacion ? actualizacion : "")));
}

static void comenzar_metodo(const char *nombre) {
    snprintf(ambitoActual, sizeof(ambitoActual), "%s#%u", nombre, ++secuenciaMetodo);
    nivelBloque = 0;
}

/* En Java lo declarado en un bloque (o en la cabecera de un for, catch o try)
   deja de existir al cerrarlo: otro bloque puede repetir el nombre. */
static void abrir_ambito(void) {
    nivelBloque++;
}

static void cerrar_ambito(void) {
    int i;
    for (i = 0; i < cantidadSimbolos; ++i)
        if (simbolos[i].nivel >= nivelBloque) simbolos[i].visible = 0;
    nivelBloque--;
}

static void terminar_metodo(void) {
    nivelBloque = 0;
    snprintf(ambitoActual, sizeof(ambitoActual), "%s", ambitoCampos);
}

static void comenzar_clase(const char *nombre) {
    snprintf(nombreClase, sizeof(nombreClase), "%s", nombre);
    /* los campos de cada clase de un mismo archivo tienen su propio ámbito */
    if (cantidadClases++ > 0)
        snprintf(ambitoCampos, sizeof(ambitoCampos), "<campos:%s>", nombre);
    snprintf(ambitoActual, sizeof(ambitoActual), "%s", ambitoCampos);
}

static const char *excepcion_python(const char *tipo) {
    int i;
    static const char *equivalencias[][2] = {
        {"RuntimeException", "RuntimeError"}, {"ArithmeticException", "ArithmeticError"},
        {"NullPointerException", "AttributeError"},
        {"ArrayIndexOutOfBoundsException", "IndexError"},
        {"IndexOutOfBoundsException", "IndexError"},
        {"StringIndexOutOfBoundsException", "IndexError"},
        {"NumberFormatException", "ValueError"},
        {"IllegalArgumentException", "ValueError"},
        {"IllegalStateException", "RuntimeError"},
        {"ClassCastException", "TypeError"},
        {"UnsupportedOperationException", "NotImplementedError"},
        {"IOException", "OSError"}, {NULL, NULL}
    };
    for (i = 0; equivalencias[i][0] != NULL; ++i)
        if (strcmp(tipo, equivalencias[i][0]) == 0) return equivalencias[i][1];
    return identificador_python(tipo);
}

static char *crear_clase(const char *nombre, const char *base, const char *cuerpo) {
    char *herencia = base && *base ? formatear("(%s)", excepcion_python(base)) : strdup("");
    return formatear("class %s%s:\n%s\n", identificador_python(nombre), herencia,
                     indentar(cuerpo));
}

/* El arranque va una sola vez y solo si alguna clase tiene static void main. */
static char *crear_programa(const char *clases) {
    if (!tieneMainEstatico) return strdup(clases);
    return formatear("import sys\n\n%s\n"
                     "if __name__ == \"__main__\":\n"
                     "    %s.main(sys.argv[1:] if hasattr(sys, \"argv\") else [])\n",
                     clases, clasePrincipal);
}

static void guardar_tabla(void) {
    int i;
    FILE *tabla = fopen("tabla_semantica.txt", "w");
    if (tabla == NULL) return;
    fprintf(tabla, "Identificador\tTipo de dato\tValor\n");
    for (i = 0; i < cantidadSimbolos; ++i)
        fprintf(tabla, "%s\t%s\t%s\n", simbolos[i].nombre,
                simbolos[i].tipo, simbolos[i].valor);
    fclose(tabla);
}

void yyerror(const char *mensaje) {
    if (archivoErrores != NULL)
        fprintf(archivoErrores, "Sintáctico\t%d\t%d\t%s\n",
                yylloc.first_line, yylloc.first_column, mensaje);
    erroresSintacticos++;
}

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "Uso: %s <archivo.java>\n", argv[0]);
        return 2;
    }
    archivoErrores = fopen("errores_semanticos.txt", "w");
    if (archivoErrores == NULL || !iniciarLexer(argv[1])) {
        fprintf(stderr, "No se pudieron abrir los archivos de entrada y salida.\n");
        if (archivoErrores != NULL) fclose(archivoErrores);
        return 2;
    }
    fprintf(archivoErrores, "Tipo\tLínea\tColumna\tDescripción\n");
    int resultado = yyparse();
    finalizarLexer();
    guardar_tabla();

    FILE *salida = fopen("traduccion.py", "w");
    if (salida != NULL) {
        if (traduccion != NULL && erroresSintacticos == 0)
            fputs(traduccion, salida);
        fclose(salida);
    }
    fclose(archivoErrores);
    return resultado != 0 || erroresSintacticos != 0 || erroresSemanticos != 0 ||
           totalErroresLexicos != 0 ? 1 : 0;
}
