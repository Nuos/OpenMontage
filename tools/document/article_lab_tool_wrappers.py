"""Article Lab tool registry wrappers exposing deterministic helpers as OpenMontage BaseTool implementations."""
from __future__ import annotations
from typing import Any
try:
    from tools.base_tool import BaseTool, ToolResult
except Exception:
    class BaseTool: pass
    class ToolResult:
        def __init__(self,success=True,data=None,artifacts=None,error=None,cost_usd=0.0,**kwargs):
            self.success=success; self.data=data or {}; self.artifacts=artifacts or []; self.error=error; self.cost_usd=cost_usd

from tools.document.publish_history_manager import PublicationHistoryManager
from tools.document.article_event_logger import log_event
from tools.document.cover_library_selector import select_cover
from tools.document.version_registry import record_version
from tools.document.article_bundle_writer import write_bundle

class PublishHistoryManagerTool(BaseTool):
    name='publish_history_manager'; version='1.0.0'; capability='publication_history'; provider='article-lab'; dependencies=[]
    def execute(self,inputs:dict[str,Any])->ToolResult:
        try:
            m=PublicationHistoryManager(inputs.get('history_root','~/Documents/wechat-final-publish')); action=inputs.get('action','check')
            if action=='import': data={'imported':m.import_markdown(inputs['publish_log_path'])}
            elif action=='append': data=m.append(inputs['entry'])
            elif action=='entries': data={'entries':m.entries()}
            else: data=m.check(inputs.get('query',{}))
            return ToolResult(success=True,data=data,cost_usd=0.0)
        except Exception as e: return ToolResult(success=False,error=str(e),cost_usd=0.0)

class ArticleEventLoggerTool(BaseTool):
    name='article_event_logger'; version='1.0.0'; capability='article_observability'; provider='article-lab'; dependencies=[]
    def execute(self,inputs:dict[str,Any])->ToolResult:
        try:
            p=log_event(inputs['project_dir'],inputs.get('event',{})); return ToolResult(success=True,data={'event_log':p},artifacts=[p],cost_usd=0.0)
        except Exception as e: return ToolResult(success=False,error=str(e),cost_usd=0.0)

class CoverLibrarySelectorTool(BaseTool):
    name='cover_library_selector'; version='1.0.0'; capability='cover_selection'; provider='article-lab'; dependencies=[]
    def execute(self,inputs:dict[str,Any])->ToolResult:
        try:
            data=select_cover(inputs.get('topic',''),inputs.get('tags',[]),inputs.get('local_dirs',[]),inputs.get('wechat_index')); return ToolResult(success=True,data=data,cost_usd=0.0)
        except Exception as e: return ToolResult(success=False,error=str(e),cost_usd=0.0)

class VersionRegistryTool(BaseTool):
    name='version_registry'; version='1.0.0'; capability='article_versioning'; provider='article-lab'; dependencies=[]
    def execute(self,inputs:dict[str,Any])->ToolResult:
        try:
            data=record_version(inputs['project_dir'],inputs['article_version'],inputs.get('change_type','patch'),inputs.get('content',''),inputs.get('reason',''),inputs.get('changed_sections',[]),inputs.get('parent_version'),inputs.get('package_version','1.0.0')); return ToolResult(success=True,data=data,cost_usd=0.0)
        except Exception as e: return ToolResult(success=False,error=str(e),cost_usd=0.0)

class ArticleBundleWriterTool(BaseTool):
    name='article_bundle_writer'; version='1.0.0'; capability='article_file_write'; provider='article-lab'; dependencies=[]
    def execute(self,inputs:dict[str,Any])->ToolResult:
        try:
            data=write_bundle(inputs['project_dir'],inputs['title'],inputs.get('content',''),inputs.get('format','html'),inputs.get('metadata')); return ToolResult(success=True,data=data,artifacts=[data['content_path'],data['metadata_path']],cost_usd=0.0)
        except Exception as e: return ToolResult(success=False,error=str(e),cost_usd=0.0)
