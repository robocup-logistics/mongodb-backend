import { getConnection } from "../services/connectionManager.js";

export async function saveKPIsToDatabase(game_id, kpiData) {
  try {
    const db = await getConnection();
    const kpisCollection = db.collection("game_kpis");
    
    const kpiDocument = {
      game_id: game_id,
      ...kpiData,
      calculated_at: new Date(),
      version: "1.0"
    };
    
    await kpisCollection.updateOne(
      { game_id: game_id },
      { $set: kpiDocument },
      { upsert: true }
    );
    
    return true;
  } catch (error) {
    console.error('[KPIs] Error saving KPIs:', error);
    throw error;
  }
}

