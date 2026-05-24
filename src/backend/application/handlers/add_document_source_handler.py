import io
from application.command.add_document_source_command import AddDocumentSourceCommand
from domain.repositories.context_repository import ContextRepository
from domain.models.context_chunk import ContextChunk
from datetime import datetime

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    from docx import Document
except ImportError:
    Document = None


class AddDocumentSourceHandler:
    """Handler para procesar documentos subidos"""

    def __init__(self, context_repo: ContextRepository):
        self.context_repo = context_repo

    async def handle(self, command: AddDocumentSourceCommand) -> dict:
        """
        Procesar documento:
        1. Extraer texto según tipo de archivo
        2. Guardar JSON con título y contenido en MongoDB
        """
        filename = command.filename.lower()

        try:
            # Extraer texto
            if filename.endswith(".txt"):
                text = self._extract_text_from_txt(command.file_content)
            elif filename.endswith(".md"):
                text = self._extract_text_from_md(command.file_content)
            elif filename.endswith(".pdf"):
                if fitz is None:
                    return {
                        "success": False,
                        "error": "Librería PDF no disponible",
                        "status_code": 500,
                    }
                text = self._extract_text_from_pdf(command.file_content)
            elif filename.endswith(".docx"):
                if Document is None:
                    return {
                        "success": False,
                        "error": "Librería DOCX no disponible",
                        "status_code": 500,
                    }
                text = self._extract_text_from_docx(command.file_content)
            else:
                return {
                    "success": False,
                    "error": f"Tipo de archivo no soportado: {filename}",
                    "status_code": 400,
                }

            chunk = ContextChunk(
                project_id=command.project_id,
                title=command.filename,
                source_type="document",
                source_identifier=command.filename,
                content=text,
                metadata={
                    "original_filename": command.filename,
                    "created_at": datetime.utcnow().isoformat(),
                },
            )

            # Guardar JSON único con título + contenido
            await self.context_repo.save_chunk(chunk)

            return {
                "success": True,
                "chunks_saved": 1,
                "message": "Documento procesado correctamente.",
            }

        except Exception as e:
            print(f"Error en AddDocumentSourceHandler: {e}")
            return {
                "success": False,
                "error": f"Error al procesar documento: {str(e)}",
                "status_code": 500,
            }

    def _extract_text_from_txt(self, content: bytes) -> str:
        """Extraer texto de archivo TXT"""
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content.decode("latin-1")

    def _extract_text_from_md(self, content: bytes) -> str:
        """Extraer texto de archivo MD (tratar como texto plano)"""
        try:
            return content.decode("utf-8")
        except UnicodeDecodeError:
            return content.decode("latin-1")

    def _extract_text_from_pdf(self, content: bytes) -> str:
        """Extraer texto de PDF usando PyMuPDF"""
        if fitz is None:
            return ""

        try:
            pdf_document = fitz.open(stream=content, filetype="pdf")
            text = ""
            for page_num in range(pdf_document.page_count):
                page = pdf_document[page_num]
                text += page.get_text()
            return text
        except Exception as e:
            print(f"Error extrayendo PDF: {e}")
            return ""

    def _extract_text_from_docx(self, content: bytes) -> str:
        """Extraer texto de DOCX usando python-docx"""
        if Document is None:
            return ""

        try:
            doc = Document(io.BytesIO(content))
            text = ""
            for para in doc.paragraphs:
                text += para.text + "\n"
            return text
        except Exception as e:
            print(f"Error extrayendo DOCX: {e}")
            return ""
