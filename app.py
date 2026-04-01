from flask import Flask, render_template, request, redirect, url_for
import psycopg2
import json
import os

app = Flask(__name__)

DATABASE_URL = os.environ.get(
    'DATABASE_URL',
    'postgresql://neondb_owner:npg_zaXSyh0fKVr8@ep-round-frost-an3rribr.c-6.us-east-1.aws.neon.tech/neondb?sslmode=require'
)

def obtener_conexion():
    try:
        return psycopg2.connect(DATABASE_URL)
    except Exception as e:
        print(f"Error: {e}")
        return None

@app.route('/')
def inicio():
    conexion = obtener_conexion()
    estado_db = "🟢 Conectado" if conexion else "🔴 Error de conexión"
    if conexion: conexion.close()
    
    id_exito = request.args.get('exito')
    msg_mov = request.args.get('msg_mov')
    
    mensaje = None
    if id_exito:
        mensaje = f"✅ ¡Factura #{id_exito} registrada con éxito!"
    elif msg_mov:
        mensaje = f"✅ ¡{msg_mov}!"
    
    return render_template('index.html', estado=estado_db, mensaje=mensaje)

@app.route('/ventas', methods=['GET', 'POST'])
def ventas():
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    mensaje = None

    if request.method == 'POST':
        carrito_json = request.form['carrito_datos']
        metodo_pago = request.form['metodo_pago']
        
        if carrito_json:
            carrito = json.loads(carrito_json)
            total_venta = sum(float(item['precio']) * int(item['unidades']) for item in carrito)

            try:
                cursor.execute("""
                    INSERT INTO Facturas (Metodo_Pago, Total_Factura) 
                    VALUES (%s, %s)
                    RETURNING ID_Factura
                """, (metodo_pago, total_venta))
                id_nueva_factura = cursor.fetchone()[0]

                for item in carrito:
                    cursor.execute("""
                        INSERT INTO Ventas (ID_Factura, ID_Producto, Unidades, Precio_Vendido, Metodo_Pago)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (id_nueva_factura, item['id_producto'], item['unidades'], item['precio'], metodo_pago))
                
                conexion.commit()
                conexion.close()
                return redirect(url_for('inicio', exito=id_nueva_factura))
                
            except Exception as e:
                mensaje = f"❌ Error: {e}"

    cursor.execute("SELECT ID_Producto, Nombre FROM Productos ORDER BY Nombre")
    lista_productos = cursor.fetchall()
    conexion.close()

    return render_template('ventas.html', productos=lista_productos, mensaje=mensaje)

@app.route('/inventario')
def inventario():
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    
    cursor.execute("SELECT ID_Producto, Nombre, Stock_Actual FROM Productos ORDER BY ID_Producto ASC")
    lista_inventario = cursor.fetchall()
    conexion.close()
    
    return render_template('inventario.html', inventario=lista_inventario)

@app.route('/movimientos', methods=['GET', 'POST'])
def movimientos():
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    mensaje = None

    if request.method == 'POST':
        movimientos_json = request.form.get('movimientos_datos')
        
        if movimientos_json:
            lista_movimientos = json.loads(movimientos_json)
            try:
                for item in lista_movimientos:
                    tipo = item['tipo']
                    id_prod = item['id_producto']
                    cantidad = int(item['cantidad'])
                    comentario = item['comentario']

                    cursor.execute("""
                        INSERT INTO Movimientos_Inventario (Tipo_Movimiento, ID_Producto, Cantidad, Comentario)
                        VALUES (%s, %s, %s, %s)
                    """, (tipo, id_prod, cantidad, comentario))
                    
                    if tipo == 'Ingreso':
                        cursor.execute("UPDATE Productos SET Stock_Actual = Stock_Actual + %s WHERE ID_Producto = %s", (cantidad, id_prod))
                    elif tipo == 'Egreso':
                        cursor.execute("UPDATE Productos SET Stock_Actual = Stock_Actual - %s WHERE ID_Producto = %s", (cantidad, id_prod))
                
                conexion.commit()
                conexion.close()
                return redirect(url_for('inicio', msg_mov="Movimientos de inventario registrados correctamente"))
            except Exception as e:
                mensaje = f"❌ Error: {e}"

    cursor.execute("SELECT ID_Producto, Nombre FROM Productos ORDER BY Nombre")
    lista_productos = cursor.fetchall()
    conexion.close()
    
    return render_template('movimientos.html', productos=lista_productos, mensaje=mensaje)

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)