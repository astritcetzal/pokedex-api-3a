from fastapi import FastAPI, HTTPException, status, Header
from pydantic import  BaseModel
from typing import List, Optional
from pydantic import ValidationError
import json
import os
import requests
import random


app = FastAPI(title="PokéDex API de Astrit") #INSTANCIA DE ESTE NOMBRE
# Definimos la contraseña secreta
CLAVE_SECRETA = "profesor_oak_1234"

ARCHIVO_DB = "pokedex.json"

# Función 1: Leer el archivo JSON del disco duro y cargarlo a la RAM
def cargar_pokedex() -> dict: # Obligar a mi función a devolver un diccionario de Python
    """Devuelve la PokéDex completa en un diccionario de Python"""
    # Si el archivo no existe, devolvemos un diccionario vacío
    if not os.path.exists(ARCHIVO_DB):
        return {}

    # Guardián y Portal para abrir un archivo del disco duro
    with open(ARCHIVO_DB, "r", encoding="utf-8") as f:
        datos_texto = json.load(f)
        # Conversión de seguridad: JSON convierte los IDs a str ("1", "2"...)
        # Los regresamos a int (1, 2...) para mantener compatibilidad con los endpoints
        return {int(k): v for k, v in datos_texto.items()}

# Función 2: Tomar los cambios de la RAM y guardarlos en el JSON del disco duro
def guardar_pokedex(pokedex_actualizada: dict):
    """Almacena el diccionario de Python en un archivo plano JSON"""
    # Guardián y Portal para abrir un archivo del disco duro
    with open(ARCHIVO_DB, "w", encoding="utf-8") as f:
        json.dump(pokedex_actualizada, f, ensure_ascii=False, indent=4)

#base de datos temporal
# agregar un nuevo campo "habilidad"

class Pokemon(BaseModel):
    id: int # ¡¡¡Este campo ahora es VITAL!!!
    nombre: str
    tipo: List[str]
    nivel: int
    habilidad: str
    movimientos: List[str]
    ataque: int
    defensa: int

class PokemonParcial(BaseModel):
    id: int | None = None
    nombre: str | None = None #[Optional[str]
    tipo: List[str] | None = None
    nivel: int | None = None
    habilidad: str  | None = None
    movimientos:List[str] | None = None
    ataque: int | None = None
    defensa: int | None = None


@app.get("/") # RAIZ
#INICIAR FUNCION
def leer_raiz():
    return {"mensaje":"¡Bienvenido a la PokéDex API! soy Astrit y mi pokemon favorito es Piplup"}

#@app.get("/pokemons")
#def obtener_todos():
# return pokedex
#-------------------
@app.get("/pokemons/catalogo")
def obtener_todos_los_pokemon_catalogo(page: int = 1, size :int = 3):
    if page <= 0 and size <= 0:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail="¡El valor recibido no es valido! Debe ingresar valores mayores a 0 para la página y el tamaño de página" )
    elif page <= 0:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail="¡El valor recibido no es valido! Debe ingresar valores mayores a 0 para la página")
    elif size <= 0:
        raise HTTPException(
            status_code = status.HTTP_400_BAD_REQUEST,
            detail="¡El valor recibido no es valido! Debe ingresar valores mayores a 0 para el tamaño de la página")
    start = (page-1)*size
    end = start + size
    pokedex_en_lista = list(pokedex.items())
    #Aplicar el slicing y volvemos a empaquetar como diccionario
    resultados_paginados = dict(pokedex_en_lista[start:end])

    #Devolvemos los metadatos y la informacion final
    return {
        "pagina_actual":page,
        "tamaño_página": size,
        "resultado":resultados_paginados

    }

#-------------------

# este es un ejemplo de path parameter - nuevo endpoint
@app.get("/pokemons/{pokemon_id}") #path
def obtener_por_id(pokemon_id: int):
    #1. Cargar los datos reales en disco duro a la RAM
    pokedex_local = cargar_pokedex()
    if pokemon_id not in pokedex_local:
        raise HTTPException(status_code=404, detail=f"¡El Pokémon con el ID# {pokemon_id} no existe en la región!")
    return pokedex_local[pokemon_id]

#hay que especificar que se lanza cuando el cliente agrega un dato que no hay en el codigo

#ejemplo query parameter  agregar la funcion de habilidad y el manejo de errores
# query parameter para poder buscar  por tipo y habilidad.
# Ejemplo de Query Parameter
@app.get("/pokemons")
# 1. Añadimos limit y offset con valores por defecto
def obtener_todos_los_pokemon(
        tipo: str = None,
        habilidad: str = None,
        limit: int = 5,
        offset: int = 0
):

    # 2. Empezamos con la base de datos completa
    # ANTES: resultados = pokedex (lee la variable global, el diccionario, de la RAM)
    # AHORA: Leer directamente la base de datos real del disco duro
    pokedex_real = cargar_pokedex()
    resultados = pokedex_real

    # --- CAPA 1: REGLAS DE NEGOCIO ---

    if tipo:
        tipo_existe = any(tipo.capitalize() in p["tipo"] for p in resultados.values())
        if not tipo_existe:
            raise HTTPException(
                status_code=404,
                detail=f"No existe ningún Pokémon de tipo {tipo.capitalize()} en la PokéDex..."
            )
        resultados = {id: p for id, p in resultados.items() if tipo.capitalize() in p["tipo"]}

    if habilidad:
        hab_existe = any(habilidad.lower() == p["habilidad"].lower() for p in resultados.values())
        if not hab_existe:
            raise HTTPException(
                status_code=404,
                detail=f"No existe ningún Pokémon con la habilidad '{habilidad}' en la PokéDex..."
            )
        resultados = {id: p for id, p in resultados.items() if habilidad.lower() == p["habilidad"].lower()}

    if not resultados:
        mensaje_error = "No se encontraron Pokémon"
        if tipo:
            mensaje_error += f" de tipo {tipo.capitalize()}"
        if habilidad:
            mensaje_error += f" con la habilidad '{habilidad}'"
        raise HTTPException(
            status_code=404,
            detail=f"{mensaje_error} en la PokéDex..."
        )

    # --- CAPA 2: PAGINACIÓN ---
    # Convertimos el diccionario en una lista para poder seccionarla
    pokedex_en_lista = list(resultados.items())

    # Aplicar el slicing y volvemos a empaquetar como diccionario
    resultados_paginados = dict(pokedex_en_lista[offset : offset + limit])

    # Devolvemos los metadatos y la información final
    return {
        #metadatos: las respuesta que se devuelven al usar una API
        "total_coincidencias": len(resultados),
        "limite_pagina": limit,
        "desplazamiento": offset,
        "resultado": resultados_paginados
    }


# Endpoint para REGISTRAR un nuevo Pokémon
@app.post("/pokemon", status_code=status.HTTP_201_CREATED)
def registrar_nuevo_pokemon(nuevo_pokemon: Pokemon, x_api_key: Optional[str]= Header(None)):
    #1. validar seguridar
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code= status.HTTP_401_UNAUTHORIZED,
            detail = f"Acceso denegado para registrar nuevo pokemon"
        )

    # 2. Cargamos la data actual del archivo
    pokedex_local = cargar_pokedex()

    # 3. Extraemos el ID real que el usuario mandó en el JSON
    nuevo_id = nuevo_pokemon.id
    ## Recibir un Pokémon: nombre "str", "tipo" List["str"]...
    # 4. Validamos que el nuevo_id no exista en la PokéDex real del disco duro
    if nuevo_id in pokedex_local:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"¡Ya existe un Pokemon con el ID #{nuevo_id}! Se trata de {pokedex_local[nuevo_id]['nombre']}"
        )
    # Si el nuevo_id es 'nuevo', REGÍSTRALO en la pokedex real del disco duro
    # 5. Insertamos el nuevo registro usando el ID real
    pokedex_local[nuevo_id] = nuevo_pokemon.model_dump(exclude={"id"})

    # 6. Guardamos los cambios en el disco duro (**PERSISTENCIA SEGURA**)
    guardar_pokedex(pokedex_local)

    return {
        "mensaje": f"¡Ya está! {nuevo_pokemon.nombre} ha sido añadido a la PokéDex con el ID #{nuevo_id}",
        "datos": pokedex_local[nuevo_id]
    }
# Endpoint para actualizar un pokemon por completo o sea reemplazo total
@app.put("/pokemon/{pokemon_id}")
def actualizar_pokemon_completo(pokemon_id:int, pokemon_actualizado: Pokemon):
    # Validar que el pokemon existe en la pokedex
    if pokemon_id not in pokedex:
        raise HTTPException (
            status_code= status.HTTP_404_NOT_FOUND,
            detail = f"No existe ningun pokemon con el ID {pokemon_id}"
        )
    # 2. Reemplazar los datos viejos con el JSON nuevo completo
    #model_dump vacia
    pokedex[pokemon_id] = pokemon_actualizado.model_dump()

    return {
        "mensaje":"Reemplazo total exitoso",
        "datos" : pokedex[pokemon_id]
    }
# Endpoint para actualizar un pokemon parcialmente
@app.patch("/pokemon/{pokemon_id}")
def actualizar_pokemon_parcial(pokemon_parcial: PokemonParcial,x_api_key: Optional[str]= Header(None) ):
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code= status.HTTP_401_UNAUTHORIZED,
            detail = f"Acceso denegado"
        )
    #1. Validad que el pokemon exista en la pokedex
    pokedex_local = cargar_pokedex()
    pokemon_id = pokemon_parcial.id
    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = f"No existe ningun pokemon con el ID {pokemon_id}!"
        )
    #2. extraer unicamente los datos a actualizar  /  usar propiedad  exclude_unset = True que excluye a los campos vacios
    datos_a_actualizar = pokemon_parcial.model_dump(exclude_unset = True, exclude={"id"})
    # 3. Actualizar solo las llaves que llegaron a datos_a_actualizar
    for llave, valor in datos_a_actualizar.items():
        pokedex_local[pokemon_id][llave] = valor
    # guardar datos en disco
    guardar_pokedex(pokedex_local)
    return {
        "mensaje":"Actualización parcial completada.",
        "datos": pokedex_local[pokemon_id]
    }
# Endpoint para liberar un pokemon de la pokedex [status_code=status.HTTP_204_NO_CONTENT esto para cumplir con rest]
@app.delete("/pokemon/{pokemon_id}")
def liberar_pokemon(pokemon_id : int, x_api_key: Optional[str]= Header(None)):
    if x_api_key != CLAVE_SECRETA:
        raise HTTPException(
            status_code= status.HTTP_401_UNAUTHORIZED,
            detail = f"Acceso denegado"
        )
    # 1. Cargamos la data actual del archivo
    pokedex_local = cargar_pokedex()
    #1. Validad que el pokemon exista en la pokedex
    if pokemon_id not in pokedex_local:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = f"No existe ningun pokémon con el ID {pokemon_id}!"
        )
    # Si el pokemon pertenece a la lista
    Lista_inicial = [1,4,7]
    if pokemon_id in Lista_inicial:
        raise HTTPException(
            status_code = status.HTTP_403_FORBIDDEN,
            detail = f"No se puede eliminar el pokémon {pokedex_local[pokemon_id]['nombre']} con el ID #{pokemon_id}!"
        )
    # 2. Extraer y borrar el pokemon de la pokedex usando  .pop()
    pokemon_liberado = pokedex_local.pop(pokemon_id)
    nombre = pokemon_liberado['nombre']
    guardar_pokedex(pokedex_local)
    return{ "mensaje":f"¡Adiós, {nombre}! Pokémon liberado existosamente" }

# endpoint para extraer información de internet
@app.get("/investigar/{nombre}", response_model=Pokemon)
def  investigar_pokemon_externo(nombre: str):
    #1. Armar la URL apuntando al servidor externo (PokéAPI)
    url_externa = f"https://pokeapi.co/api/v2/pokemon/{nombre.lower()}"

    #2. Nuestro servidor hace una llamada GET hacia internet
    respuesta = requests.get(url_externa)

    #3. Verificar si el servidor externo nos devolvió un 404
    if respuesta.status_code != status.HTTP_200_OK:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            datial = f"No hay información de {nombre.capitalize()} en la PokéAPI externa"
        )

    #4. Convertimos la respuesta cruda (raw) de internet a un diccionario de python
    datos = respuesta.json()

    #5. Transformación: extraemos solo lo que queremos de json gigante

    resumen= {
        "id": datos["id"],
        "nombre": datos["name"],
        "nivel": random.randint(1, 100),
        "tipo": [t["type"]["name"] for t in datos["types"]],
        "habilidad": datos["abilities"][0]["ability"]["name"],
        "movimientos": [m["move"]["name"] for m in datos["moves"][:4]],
        "ataque": datos["stats"][1]["base_stat"],
        "defensa": datos["stats"][2]["base_stat"]
    }

    return resumen
