import { Component, OnInit, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { forkJoin } from 'rxjs';
import { HealthlinkService } from './services/healthlink.service';
import {
  Consultation,
  ConsultationType,
  Doctor,
} from './models/healthlink.models';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './app.component.html',
  styleUrl: './app.component.scss',
})
export class AppComponent implements OnInit {
  private readonly healthlinkService = inject(HealthlinkService);

  doctors: Doctor[] = [];
  consultations: Consultation[] = [];
  selectedDoctor: Doctor | null = null;
  isDrawerOpen = false;

  consultationType: ConsultationType = 'Chat';
  preferredTime = '';
  reason = '';

  isLoading = true;
  isSubmitting = false;
  loadError = '';
  submitError = '';
  successMessage = '';

  ngOnInit(): void {
    this.loadInitialData();
  }

  loadInitialData(): void {
    this.isLoading = true;
    this.loadError = '';

    forkJoin({
      doctors: this.healthlinkService.getDoctors(),
      consultations: this.healthlinkService.getConsultations(),
    }).subscribe({
      next: ({ doctors, consultations }) => {
        this.doctors = doctors;
        this.consultations = consultations;
        this.isLoading = false;

        // Default selection matches the target mockup (Dr. Aiman Rashid)
        const defaultDoctor =
          doctors.find((d) => d.id === 'doc-aiman-rashid') ?? doctors[0] ?? null;
        if (defaultDoctor) {
          this.openBookingDrawer(defaultDoctor);
        }
      },
      error: () => {
        this.isLoading = false;
        this.loadError =
          'Unable to connect to the HealthLink API. Please ensure the backend server is running on http://localhost:3001.';
      },
    });
  }

  openBookingDrawer(doctor: Doctor): void {
    this.selectedDoctor = doctor;
    this.isDrawerOpen = true;
    this.consultationType = 'Chat';
    this.preferredTime = doctor.availableSlots[0] ?? '';
    this.reason = '';
    this.submitError = '';
    this.successMessage = '';
  }

  closeBookingDrawer(): void {
    this.isDrawerOpen = false;
    this.selectedDoctor = null;
    this.submitError = '';
  }

  selectConsultationType(type: ConsultationType): void {
    this.consultationType = type;
  }

  submitBooking(): void {
    if (!this.selectedDoctor || this.isSubmitting) {
      return;
    }

    const trimmedReason = this.reason.trim();
    if (!this.preferredTime) {
      this.submitError = 'Please select a preferred time.';
      return;
    }
    if (!trimmedReason) {
      this.submitError = 'Please enter your reason for visit.';
      return;
    }
    if (trimmedReason.length > 500) {
      this.submitError = 'Reason for visit must be 500 characters or fewer.';
      return;
    }

    this.isSubmitting = true;
    this.submitError = '';
    this.successMessage = '';

    this.healthlinkService
      .createConsultation({
        doctorId: this.selectedDoctor.id,
        type: this.consultationType,
        preferredTime: this.preferredTime,
        reason: trimmedReason,
      })
      .subscribe({
        next: (created) => {
          this.isSubmitting = false;
          this.reason = '';
          this.successMessage = `Consultation booked with ${created.doctorName} for ${created.preferredTime}.`;
          this.refreshConsultations();
        },
        error: (err) => {
          this.isSubmitting = false;
          this.submitError =
            err?.error?.error || 'Failed to book consultation. Please try again.';
        },
      });
  }

  private refreshConsultations(): void {
    this.healthlinkService.getConsultations().subscribe({
      next: (consultations) => {
        this.consultations = consultations;
      },
    });
  }
}
