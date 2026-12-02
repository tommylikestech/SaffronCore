import Clutter from 'gi://Clutter';
import St from 'gi://St';
import {InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as ModalDialog from 'resource:///org/gnome/shell/ui/modalDialog.js';

// Decorate Shell's existing authentication dialogs. Never read the password,
// replace an entry, change an action, or participate in the PAM/Polkit exchange.
export class AuthenticationBranding {
    constructor() {
        this._dialogs = new Map();
        this._injections = new InjectionManager();
        const branding = this;
        this._injections.overrideMethod(ModalDialog.ModalDialog.prototype, 'open', original => function(...args) {
            const surface = this.dialogLayout?._dialog;
            if (surface?.has_style_class_name('prompt-dialog') ||
                surface?.has_style_class_name('network-dialog')) branding.decorate(this);
            return original.apply(this, args);
        });
    }
    decorate(dialog) {
        if (this._dialogs.has(dialog) || !dialog.contentLayout) return;
        const brand = new St.BoxLayout({style_class: 'saffroncore-auth-brand',
            x_align: Clutter.ActorAlign.CENTER, y_align: Clutter.ActorAlign.CENTER});
        brand.add_child(new St.Icon({icon_name: 'saffroncore', icon_size: 38}));
        brand.add_child(new St.Label({text: 'SaffronCore', y_align: Clutter.ActorAlign.CENTER}));
        dialog.contentLayout.insert_child_at_index(brand, 0);
        dialog.dialogLayout._dialog.add_style_class_name('saffroncore-password-dialog');
        const avatar = dialog._userAvatar;
        const avatarVisible = avatar?.visible;
        // The account name stays in place; the logo becomes the prompt's image.
        avatar?.hide();
        const destroyed = dialog.connect('destroy', () => this._dialogs.delete(dialog));
        this._dialogs.set(dialog, {brand, avatar, avatarVisible, destroyed});
    }
    destroy() {
        this._injections.clear();
        for (const [dialog, item] of this._dialogs) {
            dialog.disconnect(item.destroyed);
            item.brand.destroy();
            if (item.avatar) item.avatar.visible = item.avatarVisible;
            dialog.dialogLayout._dialog.remove_style_class_name('saffroncore-password-dialog');
        }
        this._dialogs.clear();
    }
}
