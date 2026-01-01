import json
import asyncio
import os
import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Lista de bots filhos ativos
running_bots = []
owner_id = None  # Dono do bot (por padrão None)

# Detectar tokens automaticamente em mensagens encaminhadas
async def detect_token(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message and update.message.text:
        match = re.search(r"\d+:[A-Za-z0-9_-]+", update.message.text)
        if match:
            token = match.group(0)
            await update.message.reply_text(
                f"🔑 Token detectado automaticamente: {token}\n\n"
                "Agora use /set TOKEN SOURCE_ID TARGET_ID para ativar o encaminhamento."
            )

# Comandos básicos
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("✅ Bot pai ativo! Use /addchild ou /set para adicionar bots filhos.")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 Comandos disponíveis:\n"
        "/start\n/help\n/ping\n/addchild TOKEN SOURCE_ID TARGET_ID\n/listchildren\n/set TOKEN SOURCE_ID TARGET_ID\n/get\n/rem INDEX\n/set_owner USER_ID"
    )

async def ping_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🏓 Online!")

async def list_children(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not running_bots:
        await update.message.reply_text("⚠️ Nenhum bot filho ativo.")
    else:
        msg = "🔹 Bots filhos ativos:\n"
        for i, b in enumerate(running_bots):
            msg += f"{i} → Token: {b['TOKEN'][:10]}... Origem: {b['SOURCE_CHAT_ID']} -> Destino: {b['TARGET_CHAT_ID']}\n"
        await update.message.reply_text(msg)

# Encaminhamento automático
async def forward_all(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    message = update.effective_message
    source_id = context.bot_data.get("SOURCE_CHAT_ID")
    target_id = context.bot_data.get("TARGET_CHAT_ID")

    if chat and message and chat.id == source_id:
        try:
            await context.bot.forward_message(chat_id=target_id, from_chat_id=chat.id, message_id=message.message_id)
        except Exception as e:
            print(f"[ERRO] Falha ao encaminhar: {e}")

# Função para rodar cada bot filho
async def run_bot(token, source_id, target_id):
    app = Application.builder().token(token).build()
    app.bot_data["SOURCE_CHAT_ID"] = source_id
    app.bot_data["TARGET_CHAT_ID"] = target_id
    app.add_handler(MessageHandler(filters.ALL, forward_all))
    print(f"🚀 Bot filho rodando: {token[:10]}... origem {source_id} -> destino {target_id}")
    await app.start()
    await app.updater.start_polling()
    return app

# Comando para adicionar filho
async def add_child(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        token = context.args[0]
        source_id = int(context.args[1])
        target_id = int(context.args[2])

        if os.path.exists("config.json"):
            with open("config.json", "r", encoding="utf-8") as f:
                bots = json.load(f)
        else:
            bots = []

        bots.append({"TOKEN": token, "SOURCE_CHAT_ID": source_id, "TARGET_CHAT_ID": target_id})
        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(bots, f, indent=4)

        asyncio.create_task(run_bot(token, source_id, target_id))
        running_bots.append({"TOKEN": token, "SOURCE_CHAT_ID": source_id, "TARGET_CHAT_ID": target_id})

        await update.message.reply_text("✅ Bot filho adicionado e ativado em tempo real!")
    except Exception as e:
        await update.message.reply_text(f"⚠️ Erro ao adicionar bot: {e}")

async def set_child(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await add_child(update, context)

async def get_children(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await list_children(update, context)

async def rem_child(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        index = int(context.args[0])
        if 0 <= index < len(running_bots):
            removed = running_bots.pop(index)
            await update.message.reply_text(f"🗑️ Bot filho removido: {removed['TOKEN'][:10]}...")
        else:
            await update.message.reply_text("⚠️ Índice inválido.")
    except:
        await update.message.reply_text("⚠️ Use: /rem INDEX")

async def set_owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global owner_id
    try:
        owner_id = int(context.args[0])
        await update.message.reply_text(f"👑 Dono definido: {owner_id}")
    except:
        await update.message.reply_text("⚠️ Use: /set_owner USER_ID")

# Função principal corrigida para Python 3.12
def main():
    parent_token = "8518268527:AAGxp2kDx2KGNG-rertf4We22M49ayvAe2Q"  # <-- COLOQUE SEU TOKEN DO BOT PAI AQUI
    app = Application.builder().token(parent_token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("ping", ping_cmd))
    app.add_handler(CommandHandler("listchildren", list_children))
    app.add_handler(CommandHandler("addchild", add_child))
    app.add_handler(CommandHandler("set", set_child))
    app.add_handler(CommandHandler("get", get_children))
    app.add_handler(CommandHandler("rem", rem_child))
    app.add_handler(CommandHandler("set_owner", set_owner))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, detect_token))

    print("🚀 Bot pai rodando...")
    app.run_polling()  # ✅ rodando direto, sem asyncio.run()

if __name__ == "__main__":
    main()
