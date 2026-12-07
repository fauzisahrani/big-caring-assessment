export type ConsultationType = 'Chat' | 'Video Call';
export type ConsultationStatus = 'Scheduled' | 'Completed';

export interface Doctor {
  id: string;
  name: string;
  specialty: string;
  availability: string;
  avatarUrl: string;
  availableSlots: string[];
}

export interface Consultation {
  id: string;
  doctorId: string;
  doctorName: string;
  doctorSpecialty: string;
  type: ConsultationType;
  preferredTime: string;
  reason: string;
  status: ConsultationStatus;
  createdAt: string;
}

export interface CreateConsultationPayload {
  doctorId: string;
  type: ConsultationType;
  preferredTime: string;
  reason: string;
}
