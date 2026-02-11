import requests,os,json,smtplib,datetime ,pandas as pd, matplotlib.pyplot as plt
from email.message import EmailMessage
from dotenv import load_dotenv
from openai import OpenAI
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph


load_dotenv()
client = OpenAI(api_key= os.getenv("OPENAI_API_KEY"))
user = os.getenv("USER")
destinatary = os.getenv("DESTINATARY")

def getDolarPrice():
    response = requests.get("https://cl.dolarapi.com/v1/cotizaciones/usd")
    if response.status_code == 200:
        data = response.json()
        compra,venta = data["compra"],data["venta"]
        return compra,venta
    else:
        print("Failed to connect api, error type: ",response.status_code)

def generarReporte(analisis,nombre_archivo = "Reporte Diario.pdf"):
    try:
        #Procesamiento de datos
        data = pd.read_csv("Variacion_Dolar.csv")
        df = data.tail(7)
        last_file = df.iloc[-1]
        #Generar el grafico
        plt.figure(figsize=(6,3))
        plt.plot(df["Fecha"],df["Compra"], label="Compra", color="blue")
        plt.plot(df["Fecha"],df["Venta"], label="Venta", color="red")
        plt.legend()
        plt.tight_layout()
        plt.savefig("temp_plot.png")
        plt.close()

        #Crear PDF
        c = canvas.Canvas(nombre_archivo,pagesize=letter)
        width, height = letter
        styles = getSampleStyleSheet()
        estilo_texto = styles["BodyText"]
        #Titulo
        c.setFont("Helvetica-Bold", 18)
        c.drawString(50, height - 50, "Reporte de Analisis")
        #Valores actuales
        c.setFont("Helvetica-Bold", 12)
        c.drawString(20, height - 80, f"Fecha: {last_file["Fecha"]}")
        c.setFont("Helvetica", 12)
        c.drawString(50, height- 100,f"valor Compra Actual: ${last_file["Compra"]} CLP")
        c.drawString(50, height- 120,f"valor Venta Actual: ${last_file["Venta"]} CLP")

        #Insertar grafico
        c.drawImage("temp_plot.png", 50 ,height - 350 ,width=450, preserveAspectRatio=True)
        #Agregar Analisis
        c.setFont("Helvetica-Bold",12)
        c.drawString(50, height - 380 , "Analisis del dia:")
        p = Paragraph(analisis,estilo_texto)
        p.wrapOn(c,500,200)
        p.drawOn(c,50,height - 480)
        #Guardar
        c.save()
        os.remove("temp_plot.png")
        return f"Exito: Archivo '{nombre_archivo}' generado correctamente."
    except Exception as err:
        print("Ocurrio el siguiente error al generar el PDF", err)

def enviarCorreo(content_message,archivo="Reporte Diario.pdf"):
    #Configuracion del email
    message = EmailMessage()
    message.set_content(content_message)
    message["Subject"] = "Reporte diario del precio del dolar"
    message["From"] = user
    message["To"] = destinatary

    #Agregado del pdf generado
    with open(archivo, 'rb') as f:
        datos_archivo = f.read()
        nombre_archivo = f.name

    message.add_attachment(
        datos_archivo,
        maintype='application',
        subtype='pdf',
        filename=nombre_archivo
    )

    #Conexion y envio
    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(user,password=os.getenv("PASSWORD"))
            server.send_message(message)
    except Exception as err:
        print("Ocurrio un error al enviar el mensaje: ",err)
    return "Correo redactado y enviado con exito"

def updateDolar(compra,venta):
    compra,venta= compra,venta
    file = "Variacion_Dolar.csv"
    try:
        if os.path.exists(file):
            date = datetime.datetime.now()
            date = date.strftime("%d-%m-%y")
            df = pd.read_csv(file)
            new_data = pd.DataFrame([{
                "Fecha":date,
                "Compra":compra,
                "Venta":venta
            }])
            df = pd.concat([df,new_data],ignore_index=True)
            dataFrame = pd.DataFrame(df)
            df.to_csv(file, index=False)
        else:
            date = datetime.datetime.now()
            date = date.strftime("%d-%m-%y")
            df = {
                "Fecha":[date],
                "Compra":[compra],
                "Venta":[venta]
            }
            dataFrame = pd.DataFrame(df)
            dataFrame.to_csv("Variacion_Dolar.csv", index=False)
    except Exception as err:
        print("Ocurrio un error: ", err)

tools = [
    {
        "type":"function",
        "function":{
            "name":"getDolarPrice",
            "description":"""Usa esta funcion cuando se te pregunte el valor de compra y venta del dolar actualmente""",
            "parameters":{
            
            },
            "required":[]
        }
    },
    {
        "type":"function",
        "function":{
            "name":"generarReporte",
            "description":"""Usa esta funcion para generar el PDF. Siempre usala despues de obtener el valor del dolar y usa el valor de compra""",
            "parameters":{
                "type":"object",
                "properties":{
                    "analisis":{
                        "type":"string",
                        "description":"Un breve analisis de la situacion del dolar."
                    },
                    "nombre_archivo":{
                        "type":"string",
                        "description":"Nombre del archivo con extension .pdf"
                    }
                },
                "required":["nombre_archivo","analisis"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"enviarCorreo",
            "description":"Usa esta funcion para enviar un correo, agrega un mensaje para el cuerpo del email comentando un reumen del informe generado",
            "parameters":{
                "type":"object",
                "properties":{
                    "content_message":{
                        "type":"string",
                        "description":"Un breve comentario con saludo, comentario del informe y despedida."
                    },
                    "archivo":{
                        "type":"object",
                        "description":"El pdf generado anteriormente."
                    }
                },
                "required":["content_message"]
            }
        }
    },
    {
        "type":"function",
        "function":{
            "name":"updateDolar",
            "description":"Usta esta funcion para crear un csv para registrar los datos historicos del dolar, los actualiza si el csv ya esta creado.",
            "parameters":{
                "type":"object",
                "properties":{
                    "compra":{
                        "type":"string",
                        "description":"El valor de compra del dolar"
                    },
                    "venta":{
                        "type":"string",
                        "description":"El valor de venta del dolar"
                    }
                },
                "required":["compra","venta"]
            }
        }
    }
]

def ejecutar_agente(prompt):
    messages = [
        {"role":"system","content":"""Eres un analista financiero tu tarea es registrar La variacion del dolar y recomendaras comprar vender o esperar
         tu flujo de trabajo es el siguiente: 1.Lee el archivo Variacion_dolar.csv (Si no existe omite este paso). 2.Extrae el valor del dolar.
         3.Analiza el valor comparado con los valores anteriores del csv (si no existe aprovecha de usar la funcion que lo crea debes pasarle el valor que extrajiste del paso 2). 4.Analiza y genera un PDF con los datos y guardalo con el nombre Reporte Diario.pdf.
         5.Enviame esa informacion por correo. 6.Actualiza el csv(si lo hiciste en el paso 3 omite este paso)"""},
        {"role":"user","content":prompt}
    ]
    #Mapeo de funciones
    available_function = {
        "getDolarPrice":getDolarPrice,
        "generarReporte":generarReporte,
        "enviarCorreo":enviarCorreo,
        "updateDolar":updateDolar
    }

    while True:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=tools
        )

        response_message = response.choices[0].message
        messages.append(response_message)

        tool_calls = response_message.tool_calls

        if not tool_calls:
            #Si no hay mas llamadas, la IA termino todo
            final_reply = response_message.content if response_message.content else "Proceso completado"
            return final_reply

        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)

            function_call = available_function[function_name]
            results = function_call(**function_args)

            messages.append({
                "tool_call_id":tool_call.id,
                "role":"tool",
                "name":function_name,
                "content":str(results)
            })

ejecutar_agente("Obten el precio del dolar actual,Comparalo con los valores anteriores,genera un pdf y enviame un correo comentando brevemente el informe")