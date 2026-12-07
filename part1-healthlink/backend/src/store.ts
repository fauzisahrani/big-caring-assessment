import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { Consultation, DatabaseState, Doctor } from './types';

const DATA_FILE = path.resolve(process.cwd(), 'data.json');

const SEED_DOCTORS: Doctor[] = [
  {
    id: 'doc-sarah-lim',
    name: 'Dr. Sarah Lim',
    specialty: 'General Practitioner',
    availability: 'Available now',
    avatarUrl:
      'data:image/svg+xml;utf8,' +
      encodeURIComponent(
        `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><rect width="120" height="120" rx="60" fill="#dbeafe"/><circle cx="60" cy="46" r="22" fill="#93c5fd"/><path d="M24 108c4-22 20-32 36-32s32 10 36 32" fill="#60a5fa"/><text x="60" y="53" text-anchor="middle" font-family="Arial,sans-serif" font-size="18" font-weight="700" fill="#1e3a8a">SL</text></svg>`
      ),
    availableSlots: [
      'Today, 3:30 PM',
      'Today, 4:30 PM',
      'Today, 6:00 PM',
      'Tomorrow, 9:00 AM',
      'Tomorrow, 11:00 AM',
    ],
  },
  {
    id: 'doc-aiman-rashid',
    name: 'Dr. Aiman Rashid',
    specialty: 'Family Medicine',
    availability: 'Available now',
    avatarUrl:
      'data:image/svg+xml;utf8,' +
      encodeURIComponent(
        `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><rect width="120" height="120" rx="60" fill="#ccfbf1"/><circle cx="60" cy="46" r="22" fill="#5eead4"/><path d="M24 108c4-22 20-32 36-32s32 10 36 32" fill="#14b8a6"/><text x="60" y="53" text-anchor="middle" font-family="Arial,sans-serif" font-size="18" font-weight="700" fill="#134e4a">AR</text></svg>`
      ),
    availableSlots: [
      'Today, 3:30 PM',
      'Today, 4:00 PM',
      'Today, 5:30 PM',
      'Tomorrow, 9:00 AM',
      'Tomorrow, 10:30 AM',
    ],
  },
  {
    id: 'doc-priya-nair',
    name: 'Dr. Priya Nair',
    specialty: 'Internal Medicine',
    availability: 'Available now',
    avatarUrl:
      'data:image/svg+xml;utf8,' +
      encodeURIComponent(
        `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120"><rect width="120" height="120" rx="60" fill="#e0e7ff"/><circle cx="60" cy="46" r="22" fill="#a5b4fc"/><path d="M24 108c4-22 20-32 36-32s32 10 36 32" fill="#6366f1"/><text x="60" y="53" text-anchor="middle" font-family="Arial,sans-serif" font-size="18" font-weight="700" fill="#312e81">PN</text></svg>`
      ),
    availableSlots: [
      'Today, 4:00 PM',
      'Today, 5:00 PM',
      'Today, 7:30 PM',
      'Tomorrow, 9:30 AM',
      'Tomorrow, 2:00 PM',
    ],
  },
];

const SEED_CONSULTATIONS: Consultation[] = [
  {
    id: 'cons-1001',
    doctorId: 'doc-sarah-lim',
    doctorName: 'Dr. Sarah Lim',
    doctorSpecialty: 'General Practitioner',
    type: 'Chat',
    preferredTime: 'Today, 3:30 PM',
    reason: 'Persistent mild headache and fatigue since yesterday.',
    status: 'Scheduled',
    createdAt: '2026-09-10T07:30:00.000Z',
  },
  {
    id: 'cons-1002',
    doctorId: 'doc-aiman-rashid',
    doctorName: 'Dr. Aiman Rashid',
    doctorSpecialty: 'Family Medicine',
    type: 'Video Call',
    preferredTime: '08 Sep 2026, 10:00 AM',
    reason: 'Follow-up on blood pressure medication.',
    status: 'Completed',
    createdAt: '2026-09-08T02:00:00.000Z',
  },
  {
    id: 'cons-1003',
    doctorId: 'doc-priya-nair',
    doctorName: 'Dr. Priya Nair',
    doctorSpecialty: 'Internal Medicine',
    type: 'Chat',
    preferredTime: '02 Sep 2026, 2:00 PM',
    reason: 'Reviewing recent lab panel results.',
    status: 'Completed',
    createdAt: '2026-09-02T06:00:00.000Z',
  },
];

function readState(): DatabaseState {
  if (!fs.existsSync(DATA_FILE)) {
    const initial: DatabaseState = {
      doctors: SEED_DOCTORS,
      consultations: SEED_CONSULTATIONS,
    };
    fs.writeFileSync(DATA_FILE, JSON.stringify(initial, null, 2), 'utf-8');
    return initial;
  }

  const raw = fs.readFileSync(DATA_FILE, 'utf-8');
  return JSON.parse(raw) as DatabaseState;
}

function writeState(state: DatabaseState): void {
  const payload = JSON.stringify(state, null, 2);
  const tempFile = `${DATA_FILE}.tmp`;
  fs.writeFileSync(tempFile, payload, 'utf-8');
  fs.renameSync(tempFile, DATA_FILE);
}

export function getDoctors(): Doctor[] {
  return readState().doctors;
}

export function getDoctorById(doctorId: string): Doctor | undefined {
  return readState().doctors.find((d) => d.id === doctorId);
}

export function getConsultations(): Consultation[] {
  const { consultations } = readState();
  return [...consultations].sort((a, b) => {
    if (a.status !== b.status) {
      return a.status === 'Scheduled' ? -1 : 1;
    }
    return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime();
  });
}

export function createConsultation(input: {
  doctor: Doctor;
  type: 'Chat' | 'Video Call';
  preferredTime: string;
  reason: string;
}): Consultation {
  const state = readState();
  const newConsultation: Consultation = {
    id: `cons-${crypto.randomUUID().slice(0, 8)}`,
    doctorId: input.doctor.id,
    doctorName: input.doctor.name,
    doctorSpecialty: input.doctor.specialty,
    type: input.type,
    preferredTime: input.preferredTime,
    reason: input.reason,
    status: 'Scheduled',
    createdAt: new Date().toISOString(),
  };
  state.consultations.unshift(newConsultation);
  writeState(state);
  return newConsultation;
}
