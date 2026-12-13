{{- define "whisper-transcription.name" -}}
{{- .Chart.Name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- define "whisper-transcription.labels" -}}
app.kubernetes.io/name: {{ include "whisper-transcription.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}
{{- define "whisper-transcription.selectorLabels" -}}
app.kubernetes.io/name: {{ include "whisper-transcription.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}
