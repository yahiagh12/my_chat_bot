import re
import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from langchain.document_loaders import PyPDFLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from groq import Client
from fastapi.encoders import jsonable_encoder
import json
from langchain_community.llms import Ollama
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

# Modèle de requête pour le chatbot
class QueryRequest(BaseModel):
    question: str

# Fonction de nettoyage du texte
def clean_text(text):
    text = re.sub(r'\s+', ' ', text)  # Suppression des espaces et sauts de ligne excessifs
    return text.strip()  # Suppression des espaces en début/fin

# Liste des documents à indexer
documents = [
    {"path": "app/documents/Depression_symptoms_in_Canadian_psycholoo.pdf", "title": "Depression Symptoms in Canadian Psychology Graduate Students"},
]

# Initialisation de la liste des documents traités
all_docs = []

# Chargement et traitement des documents
for doc in documents:
    pdf_path = doc["path"]
    title = doc["title"]

    if not os.path.exists(pdf_path):
        print(f"⚠️ Attention : {pdf_path} non trouvé, il sera ignoré.")
        continue

    loader = PyPDFLoader(pdf_path)
    pages = loader.load()

    for page_num, page in enumerate(pages):
        cleaned_text = clean_text(page.page_content)
        all_docs.append({
            "text": cleaned_text,
            "metadata": {"source": pdf_path, "title": title, "page": page_num + 1}
        })

# Découpage du texte en chunks
text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
docs = [
    (chunk, doc["metadata"])
    for doc in all_docs
    for chunk in text_splitter.split_text(doc["text"])
]

# Création d'objets Documents
from langchain.schema import Document
final_docs = [
    Document(page_content=chunk, metadata=metadata) for chunk, metadata in docs
]

# Chargement du modèle d'embeddings
persist_directory = "MyVectorDB1.0"
embedding_function = HuggingFaceEmbeddings(model_name="sentence-transformers/multi-qa-MiniLM-L6-cos-v1")

# Création ou chargement de la base Chroma
vectorstore = Chroma.from_documents(final_docs, embedding_function, persist_directory=persist_directory)

# Configuration de la clé API Groq
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise ValueError("La clé API GROQ_API_KEY n'est pas définie.")

client = Client(api_key=api_key)

# Initialisation du modèle Groq
groq_llm = ChatGroq(model_name="llama-3.3-70b-versatile")

# Définition du prompt personnalisé
template = """ 
Tu es un **expert en automobiles et en mécanique**. 
Ton rôle est d'aider les utilisateurs avec des conseils pratiques, des informations sur les véhicules, des solutions aux problèmes mécaniques courants et des recommandations d'entretien.

### **Contexte Automobile disponible** :  
{context}

### **Historique de la conversation** :  
{chat_history}

### **Utilisateur** : {question}  

### **Assistant Automobile** :  
"""


prompt_template = PromptTemplate(
    input_variables=["history", "context", "question"],
    template=template,
)

# Initialisation de la mémoire de conversation
memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True, input_key="question")

# Création de la chaîne QA
qa_chain = RetrievalQA.from_chain_type(
    llm=groq_llm,
    chain_type="stuff",
    retriever=vectorstore.as_retriever(search_kwargs={"k": 5}),
    return_source_documents=True,
    verbose=True,
    chain_type_kwargs={"prompt": prompt_template, "memory": memory, "verbose": True}
)

@router.post("/chatPsy")
def chat(request: QueryRequest):
    try:
        response = qa_chain({"query": request.question})
        answer = response['result']

        sources = [
            {"source": doc.metadata.get("source", "Inconnu"),
             "title": doc.metadata.get("title", "Inconnu"),
             "page": doc.metadata.get("page", "Inconnue")}
            for doc in response['source_documents']
        ]

        return jsonable_encoder({"response": answer, "sources": sources})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
