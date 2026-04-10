from pydantic import BaseModel
from typing import List

# 🔥 For manual import API
class LeadURLInput(BaseModel):
    urls: List[str]

# 🔥 For LinkedIn automation API
class LinkedInFetchInput(BaseModel):
    filter_url: str