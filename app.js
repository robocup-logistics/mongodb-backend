import express from "express";
import cors from "cors";
import "dotenv/config";
import getReportsList from "./api/getReportsList.js";
import getReportById from "./api/getReportById.js";
import { spawn } from 'child_process';
import bodyParser from 'body-parser';
import { join } from 'path';
import { fileURLToPath } from 'url';
import { dirname } from 'path';
import { saveKPIsToDatabase } from "./api/saveKPIs.js";
import { getConnection } from "./services/connectionManager.js";
import getKPIAverages from "./api/getKPIAverages.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const app = express();

app.use(cors());
app.use(bodyParser.json());
app.use('/api/getKPIAverages', getKPIAverages);

app.use((_, res, next) => {
  res.header("Access-Control-Allow-Origin", "*");
  res.header(
    "Access-Control-Allow-Headers",
    "Origin, X-Requested-With, Content-Type, Accept, Authorization"
  );
  res.header(
    "Access-Control-Allow-Methods",
    "GET,PUT,POST,DELETE,PATCH,OPTIONS"
  );
  next();
});

app.use("/api/getReportsList", getReportsList);
app.use("/api/getReportById", getReportById);

app.listen(process.env.PORT, () => {
  console.log("Server listening on port " + process.env.PORT);
});

app.post('/api/transform', (req, res) => {
  const venvPythonPath = join(__dirname, 'data', 'venv', 'bin', 'python3');
  const pythonPath = process.env.PYTHON_PATH || venvPythonPath;
  const args = ['-m', 'ocel.transform_data'];

  const python = spawn(pythonPath, args, {
    cwd: process.cwd(),
    env: { ...process.env }
  });

  let output = '';
  let error = '';

  python.stdout.on('data', d => output += d.toString());
  python.stderr.on('data', d => error += d.toString());

  python.on('close', code => {
    if (code === 0) {
      res.json({
        status: 'success',
        message: output
      });
    } else {
      res.status(500).json({
        status: 'error',
        message: error || output
      });
    }
  });

  python.on('error', (err) => {
    res.status(500).json({
      status: 'error',
      message: `Failed to start Python process: ${err.message}`
    });
  });

});

app.post('/api/generateOCEL', (req, res) => {
  // Always generate OCELs for all games - no game_id needed

  // Use venv python if available, otherwise use system python3
  const venvPythonPath = join(__dirname, 'data', 'venv', 'bin', 'python3');
  const pythonPath = process.env.PYTHON_PATH || venvPythonPath;
  const args = ['-m', 'ocel.object_centric_event_log_creator'];
  // No game_id argument - always generates for all games

  const python = spawn(pythonPath, args, {
    cwd: process.cwd(),
    env: { ...process.env }
  });

  let output = '';
  let error = '';

  python.stdout.on('data', d => output += d.toString());
  python.stderr.on('data', d => error += d.toString());

  python.on('close', code => {
    if (code === 0) {
      res.json({
        status: 'success',
        message: output
      });
    } else {
      res.status(500).json({
        status: 'error',
        message: error || output
      });
    }
  });

  python.on('error', (err) => {
    res.status(500).json({
      status: 'error',
      message: `Failed to start Python process: ${err.message}`
    });
  });

});

app.post('/api/generateCalculations', (req, res) => {
  const venvPythonPath = join(__dirname, 'data', 'venv', 'bin', 'python3');
  const pythonPath = process.env.PYTHON_PATH || venvPythonPath;
  
  const calcArgs = ['-m', 'ocel.calculations'];
  const calcPython = spawn(pythonPath, calcArgs, {
    cwd: process.cwd(),
    env: { ...process.env }
  });

  let calcOutput = '';
  let calcError = '';

  calcPython.stdout.on('data', d => calcOutput += d.toString());
  calcPython.stderr.on('data', d => calcError += d.toString());

  calcPython.on('close', (calcCode) => {
    if (calcCode !== 0) {
      console.error('[Calculations] Error:', calcError || calcOutput);
      return res.status(500).json({
        status: 'error',
        message: `Error in calculations step: ${calcError || calcOutput}`
      });
    }
    
    res.json({
      status: 'success',
      message: 'Calculations completed successfully',
      calculations_output: calcOutput
    });
  });

  calcPython.on('error', (err) => {
    console.error('[Calculations] Failed to start:', err.message);
    res.status(500).json({
      status: 'error',
      message: `Failed to start calculations Python process: ${err.message}`
    });
  });
});

async function calculateKPIsForGame(game_id) {
  return new Promise((resolve, reject) => {
    const venvPythonPath = join(__dirname, 'data', 'venv', 'bin', 'python3');
    const pythonPath = process.env.PYTHON_PATH || venvPythonPath;
    
    const calcArgs = ['-m', 'ocel.derive_kpis', game_id];
    const calcPython = spawn(pythonPath, calcArgs, {
      cwd: process.cwd(),
      env: { ...process.env }
    });

    let calcOutput = '';
    let calcError = '';

    calcPython.stdout.on('data', d => calcOutput += d.toString());
    calcPython.stderr.on('data', d => calcError += d.toString());

    calcPython.on('close', async (calcCode) => {
      if (calcCode !== 0) {
        return reject(new Error(`Python process failed: ${calcError || calcOutput}`));
      }

      try {
        const trimmedOutput = calcOutput.trim();
        const lastBraceIndex = trimmedOutput.lastIndexOf('}');
        
        if (lastBraceIndex > 0) {
          let braceCount = 1;
          let startIndex = lastBraceIndex;
          for (let i = lastBraceIndex - 1; i >= 0; i--) {
            if (trimmedOutput[i] === '}') braceCount++;
            if (trimmedOutput[i] === '{') braceCount--;
            if (braceCount === 0) {
              startIndex = i;
              break;
            }
          }
          
          if (braceCount === 0) {
            const jsonString = trimmedOutput.substring(startIndex, lastBraceIndex + 1);
            const result = JSON.parse(jsonString);
            
            const finalGameId = game_id;
            const kpiData = {
              performance: result.performance,
              orders: result.orders,
              robots: result.robots,
              machines: result.machines
            };

            await saveKPIsToDatabase(finalGameId, kpiData);
            resolve({ game_id: finalGameId, status: 'success' });
            return;
          }
        }
        
        reject(new Error('Failed to parse JSON output'));
      } catch (e) {
        reject(new Error(`Failed to parse JSON: ${e.message}`));
      }
    });

    calcPython.on('error', (err) => {
      reject(new Error(`Failed to start Python process: ${err.message}`));
    });
  });
}

app.post('/api/deriveKPIs', async (req, res) => {
  try {
    const db = await getConnection();
    const gameReports = db.collection("game_report");
    
    // Hole alle Reports (optional: mit Filter, z.B. game_time >= 1200)
    const filter = req.body.filter || {};
    const reports = await gameReports.find(filter).project({ _id: 1 }).toArray();
    
    if (!reports || reports.length === 0) {
      return res.status(404).json({
        status: 'error',
        message: 'No game reports found',
        count: 0
      });
    }

    console.log(`[KPIs] 📊 Found ${reports.length} games to process`);
    
    const results = [];
    const errors = [];
    
    // Verarbeite alle Spiele sequenziell (um Server nicht zu überlasten)
    for (let i = 0; i < reports.length; i++) {
      const report = reports[i];
      const game_id = report._id.toString();
      
      console.log(`[KPIs] 🔄 Processing game ${i + 1}/${reports.length}: ${game_id}`);
      
      try {
        const result = await calculateKPIsForGame(game_id);
        results.push(result);
      } catch (error) {
        console.error(`[KPIs] Error processing game ${game_id}:`, error.message);
        errors.push({ game_id, error: error.message });
      }
    }
    
    const response = {
      status: 'success',
      total: reports.length,
      successful: results.length,
      failed: errors.length,
      results: results,
      errors: errors
    };
    
    console.log('[KPIs] 📤 Response:', JSON.stringify(response, null, 2));
    
    res.json(response);
  } catch (err) {
    console.error('[KPIs] Error in deriveKPIsAll:', err);
    res.status(500).json({
      status: 'error',
      error: err.message
    });
  }
});

app.get('/api/getKPIs', async (req, res) => {
  const game_id = req.query.game_id;
  
  if (!game_id) {
    return res.status(400).json({ 
      status: 'error',
      error: "game_id is required" 
    });
  }
  
  try {
    const db = await getConnection();
    const kpisCollection = db.collection("game_kpis"); //backup
    const kpis = await kpisCollection.findOne({ game_id: game_id });
    
    if (kpis) {
      const { _id, calculated_at, version, ...kpiData } = kpis;
      res.json({
        status: 'success',
        game_id: game_id,
        calculated_at: calculated_at,
        ...kpiData 
      });
    } else {
      res.status(404).json({ 
        status: 'error',
        error: "KPIs not found. Please calculate them first.",
        game_id: game_id
      });
    }
  } catch (err) {
    console.error(" Error fetching KPIs:", err);
    res.status(500).json({ 
      status: 'error',
      error: err.message 
    });
  }
});

app.get('/api/getAllKPIs', async (req, res) => {
  try {
    const db = await getConnection();
    const kpisCollection = db.collection("game_kpis");
    const allKPIs = await kpisCollection.find({}).toArray();
    
    res.json({
      status: 'success',
      total: allKPIs.length,
      kpis: allKPIs.map(kpi => {
        //const { _id, calculated_at, version, machines, orders, robots, stations, ...rest } = kpi;
        const { _id, calculated_at, ...rest } = kpi;

        return rest;
      })
    });
  } catch (err) {
    console.error(" Error fetching all KPIs:", err);

    res.status(500).json({ 
      status: 'error',
      error: err.message
    });
  }
});
