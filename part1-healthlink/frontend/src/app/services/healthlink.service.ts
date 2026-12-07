import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import {
  Consultation,
  CreateConsultationPayload,
  Doctor,
} from '../models/healthlink.models';

@Injectable({
  providedIn: 'root',
})
export class HealthlinkService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = 'http://localhost:3001';

  getDoctors(): Observable<Doctor[]> {
    return this.http.get<Doctor[]>(`${this.baseUrl}/doctors`);
  }

  getConsultations(): Observable<Consultation[]> {
    return this.http.get<Consultation[]>(`${this.baseUrl}/consultations`);
  }

  createConsultation(payload: CreateConsultationPayload): Observable<Consultation> {
    return this.http.post<Consultation>(`${this.baseUrl}/consultations`, payload);
  }
}
