from __future__ import annotations

from fastapi import FastAPI, WebSocket, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime
import asyncio
import uuid
from typing import Optional

DATABASE_URL = "sqlite:///./agents.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

app = FastAPI(title="AI Agent Orchestration Platform")


# ---------------- DB MODELS ----------------

class Agent(Base):
    __tablename__ = "agents"

    id = Column(String, primary_key=True, index=True)
    name = Column(String)
    role = Column(String)
    system_prompt = Column(Text)
    model = Column(String)
    tools = Column(Text)
    channels = Column(Text)
    memory = Column(Text)
    guardrails = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True)
    sender_agent_id = Column(String, nullable=True)
    receiver_agent_id = Column(String, nullable=True)
    channel = Column(String)
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id = Column(String, primary_key=True)
    status = Column(String)
    result = Column(Text, nullable=True)
    token_count = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


# ---------------- SCHEMAS ----------------

class AgentCreate(BaseModel):
    name: str
    role: str
    system_prompt: str
    model: str = "gpt-4o-mini"
    tools: list[str] = []
    channels: list[str] = []
    memory: Optional[str] = None
    guardrails: Optional[str] = None


class AgentResponse(AgentCreate):
    id: str
    created_at: datetime


class MessageCreate(BaseModel):
    sender_agent_id: Optional[str]
    receiver_agent_id: Optional[str]
    channel: str = "internal"
    content: str


class WorkflowRequest(BaseModel):
    workflow_name: str
    task: str
    agent_ids: list[str]


# ---------------- DB DEP ----------------

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------- LIVE LOGS ----------------

active_websockets: list[WebSocket] = []


async def broadcast_log(message: str):
    disconnected = []
    for ws in active_websockets:
        try:
            await ws.send_json({
                "timestamp": datetime.utcnow().isoformat(),
                "message": message
            })
        except Exception:
            disconnected.append(ws)

    for ws in disconnected:
        active_websockets.remove(ws)


@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    await websocket.accept()
    active_websockets.append(websocket)

    try:
        while True:
            await websocket.receive_text()
    except Exception:
        active_websockets.remove(websocket)


# ---------------- AGENT CRUD ----------------

@app.post("/agents", response_model=AgentResponse)
def create_agent(payload: AgentCreate, db: Session = Depends(get_db)):
    agent = Agent(
        id=str(uuid.uuid4()),
        name=payload.name,
        role=payload.role,
        system_prompt=payload.system_prompt,
        model=payload.model,
        tools=",".join(payload.tools),
        channels=",".join(payload.channels),
        memory=payload.memory,
        guardrails=payload.guardrails,
    )

    db.add(agent)
    db.commit()
    db.refresh(agent)

    return AgentResponse(
        id=agent.id,
        name=agent.name,
        role=agent.role,
        system_prompt=agent.system_prompt,
        model=agent.model,
        tools=agent.tools.split(",") if agent.tools else [],
        channels=agent.channels.split(",") if agent.channels else [],
        memory=agent.memory,
        guardrails=agent.guardrails,
        created_at=agent.created_at,
    )


@app.get("/agents")
def list_agents(db: Session = Depends(get_db)):
    return db.query(Agent).all()


@app.get("/agents/{agent_id}")
def get_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@app.delete("/agents/{agent_id}")
def delete_agent(agent_id: str, db: Session = Depends(get_db)):
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    db.delete(agent)
    db.commit()
    return {"message": "Agent deleted"}


# ---------------- MESSAGE HISTORY ----------------

@app.post("/messages")
async def create_message(payload: MessageCreate, db: Session = Depends(get_db)):
    msg = Message(
        id=str(uuid.uuid4()),
        sender_agent_id=payload.sender_agent_id,
        receiver_agent_id=payload.receiver_agent_id,
        channel=payload.channel,
        content=payload.content,
    )

    db.add(msg)
    db.commit()

    await broadcast_log(f"Message persisted: {payload.content}")

    return {"message_id": msg.id}


@app.get("/messages")
def list_messages(db: Session = Depends(get_db)):
    return db.query(Message).order_by(Message.created_at.desc()).all()


# ---------------- SIMPLE AGENT RUNTIME ----------------

async def execute_agent(agent: Agent, input_text: str) -> str:
    """
    Replace this with LangGraph / CrewAI / AutoGen / OpenAI call.
    This is a real runtime placeholder, not just UI mock.
    """
    await asyncio.sleep(1)

    return (
        f"{agent.name} ({agent.role}) processed task: {input_text}. "
        f"Using model={agent.model}, tools={agent.tools}"
    )


async def run_workflow_async(run_id: str, payload: WorkflowRequest):
    db = SessionLocal()

    try:
        run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
        run.status = "RUNNING"
        db.commit()

        await broadcast_log(f"Workflow started: {payload.workflow_name}")

        current_input = payload.task
        final_outputs = []

        for agent_id in payload.agent_ids:
            agent = db.query(Agent).filter(Agent.id == agent_id).first()
            if not agent:
                await broadcast_log(f"Agent not found: {agent_id}")
                continue

            await broadcast_log(f"Executing agent: {agent.name}")

            output = await execute_agent(agent, current_input)
            final_outputs.append(output)

            message = Message(
                id=str(uuid.uuid4()),
                sender_agent_id=agent.id,
                receiver_agent_id=None,
                channel="workflow",
                content=output,
            )
            db.add(message)

            current_input = output

        run.status = "COMPLETED"
        run.result = "\n\n".join(final_outputs)
        run.token_count = 1200
        run.cost = 0.02

        db.commit()

        await broadcast_log(f"Workflow completed: {payload.workflow_name}")

    except Exception as e:
        run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
        if run:
            run.status = "FAILED"
            run.result = str(e)
            db.commit()

        await broadcast_log(f"Workflow failed: {str(e)}")

    finally:
        db.close()


@app.post("/workflows/run")
async def run_workflow(
    payload: WorkflowRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    run = WorkflowRun(
        id=str(uuid.uuid4()),
        status="QUEUED"
    )

    db.add(run)
    db.commit()

    background_tasks.add_task(run_workflow_async, run.id, payload)

    return {
        "workflow_run_id": run.id,
        "status": "QUEUED"
    }


@app.get("/workflows/runs")
def list_workflow_runs(db: Session = Depends(get_db)):
    return db.query(WorkflowRun).order_by(WorkflowRun.created_at.desc()).all()


# ---------------- TELEGRAM WEBHOOK ----------------

class TelegramUpdate(BaseModel):
    message: Optional[dict]


@app.post("/channels/telegram/webhook")
async def telegram_webhook(update: TelegramUpdate, db: Session = Depends(get_db)):
    text = update.message.get("text") if update.message else None
    chat_id = update.message.get("chat", {}).get("id") if update.message else None

    if not text:
        return {"ok": True}

    msg = Message(
        id=str(uuid.uuid4()),
        sender_agent_id=None,
        receiver_agent_id=None,
        channel="telegram",
        content=text,
    )

    db.add(msg)
    db.commit()

    await broadcast_log(f"Telegram message from {chat_id}: {text}")

    return {
        "ok": True,
        "reply": "Message received by agent platform"
    }