package com.hugolima.toplatino;

import android.service.notification.NotificationListenerService;

/**
 * Servicio vacío: Android solo deja leer qué canción suena en otras apps
 * (Spotify, YouTube Music...) a las apps con "acceso a notificaciones".
 * TopLatino no lee ni guarda las notificaciones.
 */
public class MediaListener extends NotificationListenerService {
}
