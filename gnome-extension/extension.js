/**
 * WhisperTypist GNOME Shell Extension
 *
 * A thin panel indicator that communicates with the WhisperTypist D-Bus
 * service. Shows recording state (idle/recording/transcribing) and provides
 * a toggle button and menu.
 *
 * This extension does NO audio processing — it's purely a UI controller
 * for the background D-Bus service.
 */

import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';

import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';

const DBUS_NAME = 'org.whispertypist.Service';
const DBUS_PATH = '/org/whispertypist/Service';

const DBUS_IFACE = `
<node>
  <interface name="${DBUS_NAME}">
    <method name="ToggleRecording">
      <arg direction="out" type="s" name="new_state"/>
    </method>
    <method name="Cancel"/>
    <method name="GetState">
      <arg direction="out" type="s" name="state"/>
    </method>
    <signal name="StateChanged">
      <arg type="s" name="state"/>
    </signal>
    <signal name="TranscriptionComplete">
      <arg type="s" name="text"/>
    </signal>
    <signal name="Error">
      <arg type="s" name="message"/>
    </signal>
  </interface>
</node>`;

const WhisperTypistProxy = Gio.DBusProxy.makeProxyWrapper(DBUS_IFACE);

const ICONS = {
    idle: 'audio-input-microphone-symbolic',
    recording: 'media-record-symbolic',
    transcribing: 'emblem-synchronizing-symbolic',
    error: 'dialog-error-symbolic',
    disconnected: 'audio-input-microphone-muted-symbolic',
};

const WhisperTypistIndicator = GObject.registerClass(
class WhisperTypistIndicator extends PanelMenu.Button {
    _init(extension) {
        super._init(0.0, 'WhisperTypist');

        this._extension = extension;
        this._proxy = null;
        this._state = 'disconnected';
        this._signalIds = [];

        // Panel icon
        this._icon = new St.Icon({
            icon_name: ICONS.disconnected,
            style_class: 'system-status-icon',
        });
        this.add_child(this._icon);

        // Menu items
        this._stateItem = new PopupMenu.PopupMenuItem('Disconnected');
        this._stateItem.setSensitive(false);
        this.menu.addMenuItem(this._stateItem);

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        this._toggleItem = new PopupMenu.PopupMenuItem('Start Recording');
        this._toggleItem.connect('activate', () => this._onToggle());
        this.menu.addMenuItem(this._toggleItem);

        this._cancelItem = new PopupMenu.PopupMenuItem('Cancel');
        this._cancelItem.connect('activate', () => this._onCancel());
        this.menu.addMenuItem(this._cancelItem);

        this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());

        const prefsItem = new PopupMenu.PopupMenuItem('Preferences...');
        prefsItem.connect('activate', () => {
            GLib.spawn_command_line_async('whispertypist-preferences');
        });
        this.menu.addMenuItem(prefsItem);

        // Connect to D-Bus service
        this._connectToService();
    }

    _connectToService() {
        try {
            this._proxy = new WhisperTypistProxy(
                Gio.DBus.session,
                DBUS_NAME,
                DBUS_PATH,
                (proxy, error) => {
                    if (error) {
                        log(`WhisperTypist: Failed to connect to service: ${error.message}`);
                        this._updateState('disconnected');
                        return;
                    }

                    // Listen for state changes
                    const stateId = this._proxy.connectSignal(
                        'StateChanged',
                        (_proxy, _sender, [state]) => this._updateState(state)
                    );
                    this._signalIds.push(stateId);

                    const errorId = this._proxy.connectSignal(
                        'Error',
                        (_proxy, _sender, [message]) => {
                            Main.notify('WhisperTypist Error', message);
                            this._updateState('error');
                        }
                    );
                    this._signalIds.push(errorId);

                    const transcriptionId = this._proxy.connectSignal(
                        'TranscriptionComplete',
                        (_proxy, _sender, [text]) => {
                            const preview = text.length > 80
                                ? text.substring(0, 80) + '...'
                                : text;
                            Main.notify('WhisperTypist', preview);
                        }
                    );
                    this._signalIds.push(transcriptionId);

                    // Get initial state
                    this._proxy.GetStateRemote(([state]) => {
                        this._updateState(state);
                    });
                }
            );
        } catch (e) {
            log(`WhisperTypist: D-Bus connection error: ${e.message}`);
            this._updateState('disconnected');
        }
    }

    _updateState(state) {
        this._state = state;
        this._icon.icon_name = ICONS[state] || ICONS.idle;

        const stateLabels = {
            idle: 'Ready',
            recording: 'Recording...',
            transcribing: 'Transcribing...',
            error: 'Error',
            disconnected: 'Service not running',
        };
        this._stateItem.label.text = stateLabels[state] || state;

        // Update toggle label
        if (state === 'recording') {
            this._toggleItem.label.text = 'Stop Recording';
            this._cancelItem.setSensitive(true);
        } else {
            this._toggleItem.label.text = 'Start Recording';
            this._cancelItem.setSensitive(false);
        }

        this._toggleItem.setSensitive(
            state === 'idle' || state === 'recording'
        );

        // Add visual pulse effect when recording
        if (state === 'recording') {
            this._icon.add_style_class_name('whispertypist-recording');
        } else {
            this._icon.remove_style_class_name('whispertypist-recording');
        }
    }

    _onToggle() {
        if (!this._proxy) return;
        this._proxy.ToggleRecordingRemote(([newState]) => {
            this._updateState(newState);
        });
    }

    _onCancel() {
        if (!this._proxy) return;
        this._proxy.CancelRemote(() => {
            this._updateState('idle');
        });
    }

    destroy() {
        if (this._proxy) {
            for (const id of this._signalIds) {
                this._proxy.disconnectSignal(id);
            }
            this._signalIds = [];
            this._proxy = null;
        }
        super.destroy();
    }
});

export default class WhisperTypistExtension extends Extension {
    enable() {
        this._indicator = new WhisperTypistIndicator(this);
        Main.panel.addToStatusArea(this.uuid, this._indicator);
    }

    disable() {
        if (this._indicator) {
            this._indicator.destroy();
            this._indicator = null;
        }
    }
}
