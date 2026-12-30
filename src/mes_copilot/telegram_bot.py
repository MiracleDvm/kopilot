import asyncio
import os
import tempfile
from pathlib import Path

from .extractor import extract_visit
from .google_sheets import GoogleSheetsError, append_to_configured_google_sheet
from .storage import append_record

CSV_PATH = Path(os.getenv("MES_CSV_PATH", "data/visits.csv"))
MORTALITY_THRESHOLD = float(os.getenv("MES_MORTALITY_THRESHOLD", "0.05"))
ALLOWED_CHAT_IDS: set[int] = set()


def _transcribe(audio_path: str) -> str:
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise RuntimeError(
            "La transcription audio nécessite l'installation de l'option [audio]."
        ) from error
    model = WhisperModel(os.getenv("WHISPER_MODEL", "tiny"), device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_path, language="fr")
    return " ".join(segment.text.strip() for segment in segments).strip()


async def _record_text(text: str) -> str:
    record = extract_visit(text, mortality_threshold=MORTALITY_THRESHOLD)
    append_record(CSV_PATH, record)
    try:
        synced = await asyncio.to_thread(append_to_configured_google_sheet, record)
    except GoogleSheetsError as error:
        sync_status = f"\nCSV enregistré, mais échec Google Sheets : {error}"
    else:
        sync_status = "\nSynchronisé avec Google Sheets." if synced else ""
    response = (
        f"Visite enregistrée.\n"
        f"Commune : {record.commune or 'non détectée'}\n"
        f"Effectif : {record.livestock_count if record.livestock_count is not None else 'non détecté'}\n"
        f"Mortalité : {record.mortality_count if record.mortality_count is not None else 'non détectée'}\n"
        f"Besoin : {record.financing_need_fcfa if record.financing_need_fcfa is not None else 'non détecté'} FCFA"
    )
    if record.alert:
        response += f"\n⚠️ {record.alert}"
    return response + sync_status


async def _handle_text(update, context) -> None:
    if update.effective_chat.id not in ALLOWED_CHAT_IDS:
        await update.message.reply_text("Accès non autorisé.")
        return
    response = await _record_text(update.message.text)
    await update.message.reply_text(response)


async def _handle_voice(update, context) -> None:
    if update.effective_chat.id not in ALLOWED_CHAT_IDS:
        await update.message.reply_text("Accès non autorisé.")
        return
    voice = update.message.voice
    telegram_file = await context.bot.get_file(voice.file_id)
    with tempfile.TemporaryDirectory() as temp_dir:
        audio_path = str(Path(temp_dir) / "visit.ogg")
        await telegram_file.download_to_drive(audio_path)
        try:
            text = await asyncio.to_thread(_transcribe, audio_path)
        except RuntimeError as error:
            await update.message.reply_text(str(error))
            return
    if not text:
        await update.message.reply_text("Je n'ai pas pu transcrire cet audio. Réessayez.")
        return
    await update.message.reply_text(await _record_text(text))


def main() -> None:
    try:
        from telegram.ext import Application, CommandHandler, MessageHandler, filters
    except ImportError as error:
        raise SystemExit(
            "Installez le bot avec : pip install -e \".[bot]\""
        ) from error

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("La variable TELEGRAM_BOT_TOKEN est obligatoire.")
    allowed_chat_ids = os.getenv("MES_ALLOWED_CHAT_IDS", "")
    if not allowed_chat_ids.strip():
        raise SystemExit(
            "Définissez MES_ALLOWED_CHAT_IDS (identifiants Telegram séparés par des virgules)."
        )
    try:
        ALLOWED_CHAT_IDS.update(int(chat_id.strip()) for chat_id in allowed_chat_ids.split(","))
    except ValueError as error:
        raise SystemExit("MES_ALLOWED_CHAT_IDS doit contenir des identifiants numériques.") from error

    application = Application.builder().token(token).build()

    async def start(update, context) -> None:
        await update.message.reply_text(
            "Envoyez un compte-rendu écrit ou une note vocale en français. "
            "Les visites sont enregistrées dans le CSV local et dans Google Sheets "
            "si cette option est configurée."
        )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, _handle_text))
    application.add_handler(MessageHandler(filters.VOICE, _handle_voice))
    application.run_polling()


if __name__ == "__main__":
    main()
