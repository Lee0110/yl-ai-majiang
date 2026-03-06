class AILogger:
    def __init__(self):
        self.logs = {1: [], 2: [], 3: []}
        self.error_logs = []
        
    def add_log(self, player_index, role, content):
        if player_index in self.logs:
            self.logs[player_index].append({"role": role, "content": content})
            
    def add_error(self, player_index, error_msg, raw_response=""):
        self.error_logs.append({
            "player_index": player_index,
            "error": error_msg,
            "raw_response": raw_response
        })

# Global singleton
ai_logger = AILogger()
