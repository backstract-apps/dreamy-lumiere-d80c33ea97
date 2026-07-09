from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_personas(
    request: Request,
    db: Session,
):

    query = db.query(models.Personas)

    personas_all = query.all()
    personas_all = (
        [new_data.to_dict() for new_data in personas_all]
        if personas_all
        else personas_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"personas_all": personas_all},
    }
    return res


async def get_personas_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Personas)
    query = query.filter(and_(models.Personas.id == id))

    personas_one = query.first()

    personas_one = (
        (
            personas_one.to_dict()
            if hasattr(personas_one, "to_dict")
            else vars(personas_one)
        )
        if personas_one
        else personas_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"personas_one": personas_one},
    }
    return res


async def post_personas(
    request: Request,
    db: Session,
    raw_data: schemas.PostPersonas,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    avatar_icon: str = raw_data.avatar_icon
    system_prompt: str = raw_data.system_prompt
    tone_preset: str = raw_data.tone_preset
    is_default: Union[int, float] = raw_data.is_default
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "user_id": user_id,
        "is_default": is_default,
        "avatar_icon": avatar_icon,
        "tone_preset": tone_preset,
        "created_at_dt": created_at_dt,
        "system_prompt": system_prompt,
    }
    new_personas = models.Personas(**record_to_be_added)
    db.add(new_personas)
    db.commit()
    db.refresh(new_personas)
    personas_inserted_record = new_personas.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"personas_inserted_record": personas_inserted_record},
    }
    return res


async def put_personas_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutPersonasId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    avatar_icon: str = raw_data.avatar_icon
    system_prompt: str = raw_data.system_prompt
    tone_preset: str = raw_data.tone_preset
    is_default: Union[int, float] = raw_data.is_default
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Personas)
    query = query.filter(and_(models.Personas.id == id))
    personas_edited_record = query.first()

    if personas_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "user_id": user_id,
            "is_default": is_default,
            "avatar_icon": avatar_icon,
            "tone_preset": tone_preset,
            "created_at_dt": created_at_dt,
            "system_prompt": system_prompt,
        }.items():
            setattr(personas_edited_record, key, value)

        db.commit()

        db.refresh(personas_edited_record)

        personas_edited_record = (
            personas_edited_record.to_dict()
            if hasattr(personas_edited_record, "to_dict")
            else vars(personas_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"personas_edited_record": personas_edited_record},
    }
    return res


async def get_shared_links(
    request: Request,
    db: Session,
):

    query = db.query(models.SharedLinks)

    shared_links_all = query.all()
    shared_links_all = (
        [new_data.to_dict() for new_data in shared_links_all]
        if shared_links_all
        else shared_links_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"shared_links_all": shared_links_all},
    }
    return res


async def get_shared_links_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SharedLinks)
    query = query.filter(and_(models.SharedLinks.id == id))

    shared_links_one = query.first()

    shared_links_one = (
        (
            shared_links_one.to_dict()
            if hasattr(shared_links_one, "to_dict")
            else vars(shared_links_one)
        )
        if shared_links_one
        else shared_links_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"shared_links_one": shared_links_one},
    }
    return res


async def delete_personas_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Personas)
    query = query.filter(and_(models.Personas.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        personas_deleted = record_to_delete.to_dict()
    else:
        personas_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"personas_deleted": personas_deleted},
    }
    return res


async def post_shared_links(
    request: Request,
    db: Session,
    raw_data: schemas.PostSharedLinks,
):
    conversation_id: Union[int, float] = raw_data.conversation_id
    share_token: str = raw_data.share_token
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "share_token": share_token,
        "created_at_dt": created_at_dt,
        "expires_at_dt": expires_at_dt,
        "conversation_id": conversation_id,
    }
    new_shared_links = models.SharedLinks(**record_to_be_added)
    db.add(new_shared_links)
    db.commit()
    db.refresh(new_shared_links)
    shared_links_inserted_record = new_shared_links.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"shared_links_inserted_record": shared_links_inserted_record},
    }
    return res


async def put_shared_links_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSharedLinksId,
):
    id: str = raw_data.id
    conversation_id: Union[int, float] = raw_data.conversation_id
    share_token: str = raw_data.share_token
    expires_at_dt: str = convert_to_datetime(raw_data.expires_at_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.SharedLinks)
    query = query.filter(and_(models.SharedLinks.id == id))
    shared_links_edited_record = query.first()

    if shared_links_edited_record:
        for key, value in {
            "id": id,
            "share_token": share_token,
            "created_at_dt": created_at_dt,
            "expires_at_dt": expires_at_dt,
            "conversation_id": conversation_id,
        }.items():
            setattr(shared_links_edited_record, key, value)

        db.commit()

        db.refresh(shared_links_edited_record)

        shared_links_edited_record = (
            shared_links_edited_record.to_dict()
            if hasattr(shared_links_edited_record, "to_dict")
            else vars(shared_links_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"shared_links_edited_record": shared_links_edited_record},
    }
    return res


async def delete_shared_links_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.SharedLinks)
    query = query.filter(and_(models.SharedLinks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        shared_links_deleted = record_to_delete.to_dict()
    else:
        shared_links_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"shared_links_deleted": shared_links_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def get_user_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.UserProfiles)

    user_profiles_all = query.all()
    user_profiles_all = (
        [new_data.to_dict() for new_data in user_profiles_all]
        if user_profiles_all
        else user_profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_all": user_profiles_all},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """MPe9vSqKL6vxWVb1cGrlX1JhseZIciEOBPg9C5nYnDg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    user_profiles_one = query.first()

    user_profiles_one = (
        (
            user_profiles_one.to_dict()
            if hasattr(user_profiles_one, "to_dict")
            else vars(user_profiles_one)
        )
        if user_profiles_one
        else user_profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_one": user_profiles_one},
    }
    return res


async def get_chat_folders(
    request: Request,
    db: Session,
):

    query = db.query(models.ChatFolders)

    chat_folders_all = query.all()
    chat_folders_all = (
        [new_data.to_dict() for new_data in chat_folders_all]
        if chat_folders_all
        else chat_folders_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"chat_folders_all": chat_folders_all},
    }
    return res


async def post_user_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    display_name: str = raw_data.display_name
    avatar_url: str = raw_data.avatar_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "avatar_url": avatar_url,
        "display_name": display_name,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_user_profiles = models.UserProfiles(**record_to_be_added)
    db.add(new_user_profiles)
    db.commit()
    db.refresh(new_user_profiles)
    user_profiles_inserted_record = new_user_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_inserted_record": user_profiles_inserted_record},
    }
    return res


async def put_user_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    display_name: str = raw_data.display_name
    avatar_url: str = raw_data.avatar_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))
    user_profiles_edited_record = query.first()

    if user_profiles_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "avatar_url": avatar_url,
            "display_name": display_name,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(user_profiles_edited_record, key, value)

        db.commit()

        db.refresh(user_profiles_edited_record)

        user_profiles_edited_record = (
            user_profiles_edited_record.to_dict()
            if hasattr(user_profiles_edited_record, "to_dict")
            else vars(user_profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_edited_record": user_profiles_edited_record},
    }
    return res


async def get_chat_folders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ChatFolders)
    query = query.filter(and_(models.ChatFolders.id == id))

    chat_folders_one = query.first()

    chat_folders_one = (
        (
            chat_folders_one.to_dict()
            if hasattr(chat_folders_one, "to_dict")
            else vars(chat_folders_one)
        )
        if chat_folders_one
        else chat_folders_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"chat_folders_one": chat_folders_one},
    }
    return res


async def post_chat_folders(
    request: Request,
    db: Session,
    raw_data: schemas.PostChatFolders,
):
    user_id: Union[int, float] = raw_data.user_id
    folder_name: str = raw_data.folder_name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "folder_name": folder_name,
        "created_at_dt": created_at_dt,
    }
    new_chat_folders = models.ChatFolders(**record_to_be_added)
    db.add(new_chat_folders)
    db.commit()
    db.refresh(new_chat_folders)
    chat_folders_inserted_record = new_chat_folders.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"chat_folders_inserted_record": chat_folders_inserted_record},
    }
    return res


async def put_chat_folders_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutChatFoldersId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    folder_name: str = raw_data.folder_name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.ChatFolders)
    query = query.filter(and_(models.ChatFolders.id == id))
    chat_folders_edited_record = query.first()

    if chat_folders_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "folder_name": folder_name,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(chat_folders_edited_record, key, value)

        db.commit()

        db.refresh(chat_folders_edited_record)

        chat_folders_edited_record = (
            chat_folders_edited_record.to_dict()
            if hasattr(chat_folders_edited_record, "to_dict")
            else vars(chat_folders_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"chat_folders_edited_record": chat_folders_edited_record},
    }
    return res


async def delete_user_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserProfiles)
    query = query.filter(and_(models.UserProfiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_profiles_deleted = record_to_delete.to_dict()
    else:
        user_profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_profiles_deleted": user_profiles_deleted},
    }
    return res


async def get_user_settings(
    request: Request,
    db: Session,
):

    query = db.query(models.UserSettings)

    user_settings_all = query.all()
    user_settings_all = (
        [new_data.to_dict() for new_data in user_settings_all]
        if user_settings_all
        else user_settings_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_all": user_settings_all},
    }
    return res


async def get_bookmarks(
    request: Request,
    db: Session,
):

    query = db.query(models.Bookmarks)

    bookmarks_all = query.all()
    bookmarks_all = (
        [new_data.to_dict() for new_data in bookmarks_all]
        if bookmarks_all
        else bookmarks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookmarks_all": bookmarks_all},
    }
    return res


async def get_bookmarks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Bookmarks)
    query = query.filter(and_(models.Bookmarks.id == id))

    bookmarks_one = query.first()

    bookmarks_one = (
        (
            bookmarks_one.to_dict()
            if hasattr(bookmarks_one, "to_dict")
            else vars(bookmarks_one)
        )
        if bookmarks_one
        else bookmarks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookmarks_one": bookmarks_one},
    }
    return res


async def get_messages(
    request: Request,
    db: Session,
):

    query = db.query(models.Messages)

    messages_all = query.all()
    messages_all = (
        [new_data.to_dict() for new_data in messages_all]
        if messages_all
        else messages_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_all": messages_all},
    }
    return res


async def get_messages_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Messages)
    query = query.filter(and_(models.Messages.id == id))

    messages_one = query.first()

    messages_one = (
        (
            messages_one.to_dict()
            if hasattr(messages_one, "to_dict")
            else vars(messages_one)
        )
        if messages_one
        else messages_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_one": messages_one},
    }
    return res


async def get_conversations(
    request: Request,
    db: Session,
):

    query = db.query(models.Conversations)

    conversations_all = query.all()
    conversations_all = (
        [new_data.to_dict() for new_data in conversations_all]
        if conversations_all
        else conversations_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversations_all": conversations_all},
    }
    return res


async def get_conversations_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Conversations)
    query = query.filter(and_(models.Conversations.id == id))

    conversations_one = query.first()

    conversations_one = (
        (
            conversations_one.to_dict()
            if hasattr(conversations_one, "to_dict")
            else vars(conversations_one)
        )
        if conversations_one
        else conversations_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversations_one": conversations_one},
    }
    return res


async def delete_chat_folders_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.ChatFolders)
    query = query.filter(and_(models.ChatFolders.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        chat_folders_deleted = record_to_delete.to_dict()
    else:
        chat_folders_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"chat_folders_deleted": chat_folders_deleted},
    }
    return res


async def get_user_settings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserSettings)
    query = query.filter(and_(models.UserSettings.id == id))

    user_settings_one = query.first()

    user_settings_one = (
        (
            user_settings_one.to_dict()
            if hasattr(user_settings_one, "to_dict")
            else vars(user_settings_one)
        )
        if user_settings_one
        else user_settings_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_one": user_settings_one},
    }
    return res


async def post_conversations(
    request: Request,
    db: Session,
    raw_data: schemas.PostConversations,
):
    user_id: Union[int, float] = raw_data.user_id
    folder_id: Union[int, float] = raw_data.folder_id
    title: str = raw_data.title
    model_used: str = raw_data.model_used
    is_pinned: Union[int, float] = raw_data.is_pinned
    is_archived: Union[int, float] = raw_data.is_archived
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "title": title,
        "user_id": user_id,
        "folder_id": folder_id,
        "is_pinned": is_pinned,
        "model_used": model_used,
        "is_archived": is_archived,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
    }
    new_conversations = models.Conversations(**record_to_be_added)
    db.add(new_conversations)
    db.commit()
    db.refresh(new_conversations)
    conversations_inserted_record = new_conversations.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversations_inserted_record": conversations_inserted_record},
    }
    return res


async def post_messages(
    request: Request,
    db: Session,
    raw_data: schemas.PostMessages,
):
    conversation_id: Union[int, float] = raw_data.conversation_id
    role: str = raw_data.role
    content: str = raw_data.content
    content_type: str = raw_data.content_type
    file_url: str = raw_data.file_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "role": role,
        "content": content,
        "file_url": file_url,
        "content_type": content_type,
        "created_at_dt": created_at_dt,
        "conversation_id": conversation_id,
    }
    new_messages = models.Messages(**record_to_be_added)
    db.add(new_messages)
    db.commit()
    db.refresh(new_messages)
    messages_inserted_record = new_messages.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_inserted_record": messages_inserted_record},
    }
    return res


async def post_bookmarks(
    request: Request,
    db: Session,
    raw_data: schemas.PostBookmarks,
):
    user_id: Union[int, float] = raw_data.user_id
    message_id: Union[int, float] = raw_data.message_id
    tag: str = raw_data.tag
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "tag": tag,
        "user_id": user_id,
        "message_id": message_id,
        "created_at_dt": created_at_dt,
    }
    new_bookmarks = models.Bookmarks(**record_to_be_added)
    db.add(new_bookmarks)
    db.commit()
    db.refresh(new_bookmarks)
    bookmarks_inserted_record = new_bookmarks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookmarks_inserted_record": bookmarks_inserted_record},
    }
    return res


async def post_user_settings(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserSettings,
):
    user_id: Union[int, float] = raw_data.user_id
    theme_preference: str = raw_data.theme_preference
    api_key_config: str = raw_data.api_key_config
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "created_at_dt": created_at_dt,
        "updated_at_dt": updated_at_dt,
        "api_key_config": api_key_config,
        "theme_preference": theme_preference,
    }
    new_user_settings = models.UserSettings(**record_to_be_added)
    db.add(new_user_settings)
    db.commit()
    db.refresh(new_user_settings)
    user_settings_inserted_record = new_user_settings.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_inserted_record": user_settings_inserted_record},
    }
    return res


async def put_conversations_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutConversationsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    folder_id: Union[int, float] = raw_data.folder_id
    title: str = raw_data.title
    model_used: str = raw_data.model_used
    is_pinned: Union[int, float] = raw_data.is_pinned
    is_archived: Union[int, float] = raw_data.is_archived
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Conversations)
    query = query.filter(and_(models.Conversations.id == id))
    conversations_edited_record = query.first()

    if conversations_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "user_id": user_id,
            "folder_id": folder_id,
            "is_pinned": is_pinned,
            "model_used": model_used,
            "is_archived": is_archived,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
        }.items():
            setattr(conversations_edited_record, key, value)

        db.commit()

        db.refresh(conversations_edited_record)

        conversations_edited_record = (
            conversations_edited_record.to_dict()
            if hasattr(conversations_edited_record, "to_dict")
            else vars(conversations_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversations_edited_record": conversations_edited_record},
    }
    return res


async def delete_conversations_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Conversations)
    query = query.filter(and_(models.Conversations.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        conversations_deleted = record_to_delete.to_dict()
    else:
        conversations_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"conversations_deleted": conversations_deleted},
    }
    return res


async def put_messages_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutMessagesId,
):
    id: str = raw_data.id
    conversation_id: Union[int, float] = raw_data.conversation_id
    role: str = raw_data.role
    content: str = raw_data.content
    content_type: str = raw_data.content_type
    file_url: str = raw_data.file_url
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Messages)
    query = query.filter(and_(models.Messages.id == id))
    messages_edited_record = query.first()

    if messages_edited_record:
        for key, value in {
            "id": id,
            "role": role,
            "content": content,
            "file_url": file_url,
            "content_type": content_type,
            "created_at_dt": created_at_dt,
            "conversation_id": conversation_id,
        }.items():
            setattr(messages_edited_record, key, value)

        db.commit()

        db.refresh(messages_edited_record)

        messages_edited_record = (
            messages_edited_record.to_dict()
            if hasattr(messages_edited_record, "to_dict")
            else vars(messages_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_edited_record": messages_edited_record},
    }
    return res


async def put_bookmarks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutBookmarksId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    message_id: Union[int, float] = raw_data.message_id
    tag: str = raw_data.tag
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Bookmarks)
    query = query.filter(and_(models.Bookmarks.id == id))
    bookmarks_edited_record = query.first()

    if bookmarks_edited_record:
        for key, value in {
            "id": id,
            "tag": tag,
            "user_id": user_id,
            "message_id": message_id,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(bookmarks_edited_record, key, value)

        db.commit()

        db.refresh(bookmarks_edited_record)

        bookmarks_edited_record = (
            bookmarks_edited_record.to_dict()
            if hasattr(bookmarks_edited_record, "to_dict")
            else vars(bookmarks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookmarks_edited_record": bookmarks_edited_record},
    }
    return res


async def delete_bookmarks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Bookmarks)
    query = query.filter(and_(models.Bookmarks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        bookmarks_deleted = record_to_delete.to_dict()
    else:
        bookmarks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"bookmarks_deleted": bookmarks_deleted},
    }
    return res


async def delete_messages_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Messages)
    query = query.filter(and_(models.Messages.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        messages_deleted = record_to_delete.to_dict()
    else:
        messages_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_deleted": messages_deleted},
    }
    return res


async def put_user_settings_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserSettingsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    theme_preference: str = raw_data.theme_preference
    api_key_config: str = raw_data.api_key_config
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.UserSettings)
    query = query.filter(and_(models.UserSettings.id == id))
    user_settings_edited_record = query.first()

    if user_settings_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "created_at_dt": created_at_dt,
            "updated_at_dt": updated_at_dt,
            "api_key_config": api_key_config,
            "theme_preference": theme_preference,
        }.items():
            setattr(user_settings_edited_record, key, value)

        db.commit()

        db.refresh(user_settings_edited_record)

        user_settings_edited_record = (
            user_settings_edited_record.to_dict()
            if hasattr(user_settings_edited_record, "to_dict")
            else vars(user_settings_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_edited_record": user_settings_edited_record},
    }
    return res


async def delete_user_settings_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserSettings)
    query = query.filter(and_(models.UserSettings.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_settings_deleted = record_to_delete.to_dict()
    else:
        user_settings_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_settings_deleted": user_settings_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJoaHVzc2FpbjYxNTEyQGdtYWlsLmNvbSIsICJ1c2VyX2lkIjogIjE4NGQ1NTJmNTA5MjRiNGE4YzNiZGYyZjdlMDZjZDYwIiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMDEiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIkh1c3NhaW5IdXNzYWluIiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzg0MjEwOTc1LCAiZXhwaXJ5X3RpbWUiOiAxNzg0MjEwOTc1faqj7apWN_mGVbFUfKJJt73S_lmpfeWV7tWVC80NL1do_u0B98pLqqp6cRQI-a2O_THZcq-_RLdLpdXCglsvSAE",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://cc1fbde45ead-in-south-01.mayson.dev/sigma/api/v1/sso/auth/google/login?collection_id=coll_44855d67e00943ef811525408b17bfdb",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """MPe9vSqKL6vxWVb1cGrlX1JhseZIciEOBPg9C5nYnDg="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """MPe9vSqKL6vxWVb1cGrlX1JhseZIciEOBPg9C5nYnDg=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
