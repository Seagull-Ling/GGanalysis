import os
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')
USERS_FILE = os.path.join(DATA_DIR, 'users.xlsx')

def ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

class User:
    def __init__(self, username: str, password: str, role: str = 'user'):
        self.username = username
        self.password = password
        self.role = role

class DataManager:
    def __init__(self):
        ensure_data_dir()
        self._init_users_file()
    
    def _init_users_file(self):
        if not os.path.exists(USERS_FILE):
            default_users = [
                {'username': 'admin', 'password': 'admin123', 'role': 'admin'},
                {'username': 'user1', 'password': 'user123', 'role': 'user'},
                {'username': 'user2', 'password': 'user456', 'role': 'user'},
            ]
            df = pd.DataFrame(default_users)
            df.to_excel(USERS_FILE, index=False)
    
    def get_all_users(self) -> pd.DataFrame:
        if os.path.exists(USERS_FILE):
            return pd.read_excel(USERS_FILE)
        return pd.DataFrame(columns=['username', 'password', 'role'])
    
    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        df = self.get_all_users()
        user_row = df[df['username'] == username]
        if not user_row.empty:
            return user_row.iloc[0].to_dict()
        return None
    
    def validate_user(self, username: str, password: str) -> Optional[User]:
        user = self.get_user(username)
        if user and user['password'] == password:
            return User(user['username'], user['password'], user['role'])
        return None
    
    def add_user(self, username: str, password: str, role: str = 'user') -> bool:
        if self.get_user(username) is not None:
            return False
        df = self.get_all_users()
        new_user = pd.DataFrame([{'username': username, 'password': password, 'role': role}])
        df = pd.concat([df, new_user], ignore_index=True)
        df.to_excel(USERS_FILE, index=False)
        return True
    
    def delete_user(self, username: str) -> bool:
        if username == 'admin':
            return False
        df = self.get_all_users()
        df = df[df['username'] != username]
        df.to_excel(USERS_FILE, index=False)
        return True
    
    def update_password(self, username: str, new_password: str) -> bool:
        df = self.get_all_users()
        if username not in df['username'].values:
            return False
        df.loc[df['username'] == username, 'password'] = new_password
        df.to_excel(USERS_FILE, index=False)
        return True
    
    def reset_password(self, username: str) -> bool:
        default_password = '123456'
        return self.update_password(username, default_password)

class HistoryRecord:
    def __init__(self, 
                 record_id: int,
                 timestamp: str,
                 game: str,
                 model: str,
                 model_name: str,
                 parameters: Dict[str, Any],
                 result: Dict[str, Any]):
        self.record_id = record_id
        self.timestamp = timestamp
        self.game = game
        self.model = model
        self.model_name = model_name
        self.parameters = parameters
        self.result = result

class HistoryManager:
    def __init__(self, username: str):
        self.username = username
        ensure_data_dir()
        self.history_file = os.path.join(DATA_DIR, f'history_{username}.xlsx')
        self._init_history_file()
    
    def _init_history_file(self):
        if not os.path.exists(self.history_file):
            df = pd.DataFrame(columns=[
                'record_id', 'timestamp', 'game', 'model', 'model_name',
                'parameters', 'result'
            ])
            df.to_excel(self.history_file, index=False)
    
    def get_all_history(self) -> List[HistoryRecord]:
        if not os.path.exists(self.history_file):
            return []
        
        df = pd.read_excel(self.history_file)
        records = []
        for _, row in df.iterrows():
            try:
                parameters = eval(row['parameters']) if isinstance(row['parameters'], str) else {}
                result = eval(row['result']) if isinstance(row['result'], str) else {}
            except:
                parameters = {}
                result = {}
            
            record = HistoryRecord(
                record_id=int(row['record_id']),
                timestamp=str(row['timestamp']),
                game=str(row['game']),
                model=str(row['model']),
                model_name=str(row['model_name']),
                parameters=parameters,
                result=result
            )
            records.append(record)
        return records
    
    def add_record(self, 
                   game: str, 
                   model: str, 
                   model_name: str,
                   parameters: Dict[str, Any],
                   result: Dict[str, Any]) -> int:
        df = pd.read_excel(self.history_file) if os.path.exists(self.history_file) else pd.DataFrame()
        
        if df.empty:
            record_id = 1
        else:
            record_id = int(df['record_id'].max()) + 1
        
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        new_record = pd.DataFrame([{
            'record_id': record_id,
            'timestamp': timestamp,
            'game': game,
            'model': model,
            'model_name': model_name,
            'parameters': str(parameters),
            'result': str(result)
        }])
        
        df = pd.concat([df, new_record], ignore_index=True)
        df.to_excel(self.history_file, index=False)
        return record_id
    
    def delete_record(self, record_id: int) -> bool:
        if not os.path.exists(self.history_file):
            return False
        
        df = pd.read_excel(self.history_file)
        df = df[df['record_id'] != record_id]
        df.to_excel(self.history_file, index=False)
        return True
