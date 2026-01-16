import chromadb
from datetime import datetime, timedelta
from typing import List, Dict
import json


class ShortTermMemory:
    def __init__(self, persist_directory: str = "./chroma_data"):
        self.client = chromadb.PersistentClient(path=persist_directory)
        self.collection = self.client.get_or_create_collection(
            name="incident_patterns",
            metadata={"description": "7-day incident pattern storage"}
        )
    
    def store_incident(self, incident_id: str, symptoms: Dict, outcome: str, metadata: Dict):
        """Store incident pattern in vector DB"""
        document = json.dumps({
            "symptoms": symptoms,
            "outcome": outcome,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        self.collection.add(
            documents=[document],
            ids=[incident_id],
            metadatas=[{
                "timestamp": datetime.utcnow().isoformat(),
                "outcome": outcome,
                **metadata
            }]
        )
    
    def find_similar_incidents(self, symptoms: Dict, limit: int = 5) -> List[Dict]:
        """Find similar incidents using vector similarity search"""
        query_text = json.dumps(symptoms)
        
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=limit
            )
            
            similar_incidents = []
            if results['documents'] and results['documents'][0]:
                for doc, metadata in zip(results['documents'][0], results['metadatas'][0]):
                    incident_data = json.loads(doc)
                    similar_incidents.append({
                        "symptoms": incident_data.get("symptoms"),
                        "outcome": incident_data.get("outcome"),
                        "timestamp": metadata.get("timestamp"),
                        "metadata": metadata
                    })
            
            return similar_incidents
        except Exception as e:
            print(f"Error finding similar incidents: {e}")
            return []
    
    def cleanup_old_patterns(self, days: int = 7):
        """Remove patterns older than specified days"""
        cutoff = datetime.utcnow() - timedelta(days=days)
        
        try:
            all_items = self.collection.get()
            old_ids = []
            
            for item_id, metadata in zip(all_items['ids'], all_items['metadatas']):
                timestamp = datetime.fromisoformat(metadata.get('timestamp', ''))
                if timestamp < cutoff:
                    old_ids.append(item_id)
            
            if old_ids:
                self.collection.delete(ids=old_ids)
                print(f"Cleaned up {len(old_ids)} old patterns")
        except Exception as e:
            print(f"Error cleaning up old patterns: {e}")
