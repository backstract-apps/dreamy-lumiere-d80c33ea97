from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Bookmarks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message_id: Optional[Union[int, float]]=None
    tag: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadBookmarks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message_id: Optional[Union[int, float]]=None
    tag: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class ChatFolders(BaseModel):
    user_id: Optional[Union[int, float]]=None
    folder_name: str
    created_at_dt: Optional[Any]=None


class ReadChatFolders(BaseModel):
    user_id: Optional[Union[int, float]]=None
    folder_name: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Conversations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    folder_id: Optional[Union[int, float]]=None
    title: Optional[str]=None
    model_used: Optional[str]=None
    is_pinned: Optional[Union[int, float]]=None
    is_archived: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadConversations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    folder_id: Optional[Union[int, float]]=None
    title: Optional[str]=None
    model_used: Optional[str]=None
    is_pinned: Optional[Union[int, float]]=None
    is_archived: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Messages(BaseModel):
    conversation_id: Optional[Union[int, float]]=None
    role: str
    content: Optional[str]=None
    content_type: Optional[str]=None
    file_url: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadMessages(BaseModel):
    conversation_id: Optional[Union[int, float]]=None
    role: str
    content: Optional[str]=None
    content_type: Optional[str]=None
    file_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Personas(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    avatar_icon: Optional[str]=None
    system_prompt: Optional[str]=None
    tone_preset: Optional[str]=None
    is_default: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadPersonas(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    avatar_icon: Optional[str]=None
    system_prompt: Optional[str]=None
    tone_preset: Optional[str]=None
    is_default: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class SharedLinks(BaseModel):
    conversation_id: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    expires_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadSharedLinks(BaseModel):
    conversation_id: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    expires_at_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserSettings(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    api_key_config: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadUserSettings(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    api_key_config: Optional[str]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostPersonas(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=255)
    avatar_icon: Optional[str]=None
    system_prompt: Optional[str]=None
    tone_preset: Optional[str]=None
    is_default: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutPersonasId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=255)
    avatar_icon: Optional[str]=None
    system_prompt: Optional[str]=None
    tone_preset: Optional[str]=None
    is_default: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSharedLinks(BaseModel):
    conversation_id: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    expires_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSharedLinksId(BaseModel):
    id: str = Field(..., max_length=100)
    conversation_id: Optional[Union[int, float]]=None
    share_token: Optional[str]=None
    expires_at_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostUserProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    display_name: Optional[str]=None
    avatar_url: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostChatFolders(BaseModel):
    user_id: Optional[Union[int, float]]=None
    folder_name: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutChatFoldersId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    folder_name: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostConversations(BaseModel):
    user_id: Optional[Union[int, float]]=None
    folder_id: Optional[Union[int, float]]=None
    title: Optional[str]=None
    model_used: Optional[str]=None
    is_pinned: Optional[Union[int, float]]=None
    is_archived: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostMessages(BaseModel):
    conversation_id: Optional[Union[int, float]]=None
    role: str = Field(..., max_length=50)
    content: Optional[str]=None
    content_type: Optional[str]=None
    file_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostBookmarks(BaseModel):
    user_id: Optional[Union[int, float]]=None
    message_id: Optional[Union[int, float]]=None
    tag: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserSettings(BaseModel):
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    api_key_config: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutConversationsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    folder_id: Optional[Union[int, float]]=None
    title: Optional[str]=None
    model_used: Optional[str]=None
    is_pinned: Optional[Union[int, float]]=None
    is_archived: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutMessagesId(BaseModel):
    id: str = Field(..., max_length=100)
    conversation_id: Optional[Union[int, float]]=None
    role: str = Field(..., max_length=50)
    content: Optional[str]=None
    content_type: Optional[str]=None
    file_url: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutBookmarksId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    message_id: Optional[Union[int, float]]=None
    tag: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserSettingsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    theme_preference: Optional[str]=None
    api_key_config: Optional[str]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetPersonasIdQueryParams(BaseModel):
    """Query parameter validation for get_personas_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSharedLinksIdQueryParams(BaseModel):
    """Query parameter validation for get_shared_links_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeletePersonasIdQueryParams(BaseModel):
    """Query parameter validation for delete_personas_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSharedLinksIdQueryParams(BaseModel):
    """Query parameter validation for delete_shared_links_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetChatFoldersIdQueryParams(BaseModel):
    """Query parameter validation for get_chat_folders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetBookmarksIdQueryParams(BaseModel):
    """Query parameter validation for get_bookmarks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetMessagesIdQueryParams(BaseModel):
    """Query parameter validation for get_messages_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetConversationsIdQueryParams(BaseModel):
    """Query parameter validation for get_conversations_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteChatFoldersIdQueryParams(BaseModel):
    """Query parameter validation for delete_chat_folders_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserSettingsIdQueryParams(BaseModel):
    """Query parameter validation for get_user_settings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteConversationsIdQueryParams(BaseModel):
    """Query parameter validation for delete_conversations_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteBookmarksIdQueryParams(BaseModel):
    """Query parameter validation for delete_bookmarks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteMessagesIdQueryParams(BaseModel):
    """Query parameter validation for delete_messages_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserSettingsIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_settings_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
