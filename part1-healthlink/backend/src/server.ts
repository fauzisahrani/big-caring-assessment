import express, { Request, Response } from 'express';
import cors from 'cors';
import {
  createConsultation,
  getConsultations,
  getDoctorById,
  getDoctors,
} from './store';
import { ConsultationType } from './types';

const app = express();
const PORT = Number(process.env.PORT) || 3001;

app.use(cors());
app.use(express.json());

app.get('/', (_req: Request, res: Response) => {
  res.json({
    service: 'healthlink-backend',
    status: 'ok',
    endpoints: ['/health', '/doctors', '/consultations'],
  });
});

app.get('/health', (_req: Request, res: Response) => {
  res.json({ status: 'ok', service: 'healthlink-backend' });
});

app.get('/doctors', (_req: Request, res: Response) => {
  res.json(getDoctors());
});

app.get('/consultations', (_req: Request, res: Response) => {
  res.json(getConsultations());
});

app.post('/consultations', (req: Request, res: Response) => {
  const { doctorId, type, preferredTime, reason } = req.body ?? {};

  if (typeof doctorId !== 'string' || !doctorId.trim()) {
    res.status(400).json({ error: 'doctorId is required.' });
    return;
  }

  const doctor = getDoctorById(doctorId.trim());
  if (!doctor) {
    res.status(404).json({ error: `Doctor not found for id "${doctorId}".` });
    return;
  }

  const validTypes: ConsultationType[] = ['Chat', 'Video Call'];
  if (!validTypes.includes(type)) {
    res.status(400).json({ error: 'type must be either "Chat" or "Video Call".' });
    return;
  }

  if (typeof preferredTime !== 'string' || !preferredTime.trim()) {
    res.status(400).json({ error: 'preferredTime is required.' });
    return;
  }

  if (typeof reason !== 'string' || !reason.trim()) {
    res.status(400).json({ error: 'reason is required.' });
    return;
  }

  if (reason.trim().length > 500) {
    res.status(400).json({ error: 'reason must be 500 characters or fewer.' });
    return;
  }

  const created = createConsultation({
    doctor,
    type,
    preferredTime: preferredTime.trim(),
    reason: reason.trim(),
  });

  res.status(201).json(created);
});

app.use((err: unknown, _req: Request, res: Response, _next: express.NextFunction) => {
  console.error('Unhandled API error:', err);
  res.status(500).json({ error: 'Internal server error.' });
});

app.listen(PORT, () => {
  console.log(`HealthLink API server listening on http://localhost:${PORT}`);
});
