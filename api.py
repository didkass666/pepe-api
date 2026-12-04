import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from database import (
    get_or_create_user, update_balance, get_balance,
    add_to_inventory, add_xp, get_pity, set_pity, init_db
)
from cases import CASES, roll_case

app = FastAPI(title="Pepe Casino API")

# 🔥 CORS — разрешаем запросы от Netlify и любого другого источника
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Модель запроса от Godot
class OpenCaseRequest(BaseModel):
    user_id: int
    username: str
    case_key: str

# Инициализируем базу данных при запуске сервера
@app.on_event("startup")
async def startup_event():
    await init_db()
    print("✅ База данных инициализирована на сервере!")

@app.post("/open_case")
async def open_case(request: OpenCaseRequest):
    # 1. Проверяем/создаём пользователя
    user = await get_or_create_user(request.user_id, request.username)
    
    # 2. Проверяем кейс
    if request.case_key not in CASES:
        raise HTTPException(status_code=400, detail="Неизвестный кейс")
    
    case = CASES[request.case_key]
    
    # 3. Проверяем баланс
    balance = await get_balance(request.user_id)
    if balance < case["price"]:
        raise HTTPException(status_code=400, detail="Недостаточно монет")
    
    # 4. Списываем монеты
    await update_balance(request.user_id, -case["price"])
    
    # 5. Крутим дроп с pity
    pity = await get_pity(request.user_id)
    drop, new_pity, guaranteed = roll_case(request.case_key, pity)
    await set_pity(request.user_id, new_pity)
    
    # 6. Сохраняем в инвентарь
    await add_to_inventory(request.user_id, drop["name"], drop["rarity"])
    
    # 7. Начисляем награду и XP
    await update_balance(request.user_id, drop["reward"])
    xp_gain = case["price"] // 10
    new_level, leveled_up = await add_xp(request.user_id, xp_gain)
    
    # 8. Возвращаем результат Godot
    new_balance = await get_balance(request.user_id)
    
    return {
        "item": drop["name"],
        "rarity": drop["rarity"],
        "reward": drop["reward"],
        "profit": drop["reward"] - case["price"],
        "xp_gain": xp_gain,
        "new_level": new_level,
        "leveled_up": leveled_up,
        "guaranteed": guaranteed,
        "new_balance": new_balance,
        "pity": new_pity,
    }

@app.get("/balance/{user_id}")
async def get_user_balance(user_id: int):
    balance = await get_balance(user_id)
    return {"balance": balance}

@app.get("/")
async def root():
    return {"status": "API is running", "message": "Pepe Casino API works!"}

# Запуск для локального теста (Render использует uvicorn через Procfile)
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)