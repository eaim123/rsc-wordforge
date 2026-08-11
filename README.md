# RSC WordForge

**Advanced Wordlist Generator**

RSC WordForge es una herramienta educativa para la generación de wordlists mediante combinaciones, patrones y conjuntos de caracteres personalizados.

Desarrollado por **Eddy Infante M**

RSC • Routing • Switching • Cyber

---

## Características

- Generación por combinaciones
- Generación mediante patrones
- Minúsculas
- Mayúsculas
- Números
- Caracteres especiales
- Charset personalizado
- Estimación previa de combinaciones
- Estimación de tamaño
- Límite preventivo para listas grandes
- Interfaz gráfica
- CLI
- Selector gráfico de archivo de salida
- Barra de progreso
- Generación en segundo plano
- Botón para detener la generación
- Conservación del archivo parcial al detener

---

## Patrones

RSC WordForge utiliza los siguientes símbolos:

    @  = letras minúsculas
    ,  = letras mayúsculas
    %  = números
    ^  = caracteres especiales

Ejemplo:

    rsc-wordforge pattern \
        --template "@@%%" \
        --output wordlist.txt

Esto genera combinaciones desde:

    aa00

hasta:

    zz99

---

## Estimación

Antes de generar una wordlist puede calcular la cantidad de combinaciones y el tamaño aproximado.

Ejemplo:

    rsc-wordforge estimate \
        --min 6 \
        --max 6 \
        --preset alnum

---

## Generación

Ejemplo utilizando números:

    rsc-wordforge generate \
        --min 4 \
        --max 4 \
        --preset digits \
        --output numeros.txt

---

## Instalación en Kali Linux

Primero actualice los repositorios:

    sudo apt update

Después instale el paquete Debian:

    sudo apt install ./rsc-wordforge_0.1.0_amd64.deb

---

## Abrir la interfaz gráfica

Ejecute:

    rsc-wordforge start

RSC WordForge se inicia en segundo plano.

También puede abrir la aplicación directamente desde el menú de aplicaciones de Kali Linux.

---

## Comandos disponibles

Para consultar la ayuda:

    rsc-wordforge --help

Comandos principales:

    start
    version
    status
    estimate
    generate
    pattern

---

## Versión

RSC WordForge 0.1.0

---

## SHA-256 del instalador 0.1.0

Archivo:

    rsc-wordforge_0.1.0_amd64.deb

SHA-256:

    e0016460262e7e539befda6215befa2232c51be53163d38b923ad370fb84569d

---

## Propósito

RSC WordForge forma parte de la familia de herramientas educativas RSC.

Está orientado al aprendizaje, experimentación y uso en laboratorios controlados de ciberseguridad.
