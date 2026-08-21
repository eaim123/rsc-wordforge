import sys
from itertools import product
from pathlib import Path

from PySide6.QtCore import (
    QObject,
    QThread,
    Qt,
    Signal,
    Slot,
)
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from rscwordforge.core.generator import (
    estimate_combinations,
    estimate_size_bytes,
    human_size,
)

from rscwordforge.core.pattern import (
    PATTERN_MAP,
    analyze_pattern,
)


VERSION = "0.1.0"

ASSET_DIR = (
    Path(__file__)
    .resolve()
    .parent
    .parent
    / "assets"
)

APP_ICON = ASSET_DIR / "rsc-wordforge.png"

LOWERCASE = "abcdefghijklmnopqrstuvwxyz"
UPPERCASE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?/"

SAFE_LIMIT_BYTES = 500 * 1024 * 1024


# =========================================================
# GENERATION WORKER
# =========================================================

class GenerationWorker(QObject):

    progress = Signal(int, int, int)
    finished = Signal(str, int, int)
    cancelled = Signal(str, int, int)
    error = Signal(str)

    def __init__(
        self,
        mode,
        output,
        minimum=None,
        maximum=None,
        charset=None,
        template=None,
        total=0,
    ):
        super().__init__()

        self.mode = mode
        self.output = Path(output).expanduser().resolve()

        self.minimum = minimum
        self.maximum = maximum
        self.charset = charset

        self.template = template

        self.total = total

        self._cancel_requested = False


    @Slot()
    def cancel(self):

        self._cancel_requested = True


    @Slot()
    def run(self):

        try:

            self.output.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            written = 0

            # Emitimos progreso cada cierta cantidad de
            # entradas para no saturar la interfaz.
            update_every = max(
                1,
                min(
                    5000,
                    max(1, self.total // 1000),
                ),
            )

            with self.output.open(
                "w",
                encoding="utf-8",
                newline="\n",
            ) as file:

                # =================================================
                # COMBINATIONS
                # =================================================

                if self.mode == "combinations":

                    for length in range(
                        self.minimum,
                        self.maximum + 1,
                    ):

                        for chars in product(
                            self.charset,
                            repeat=length,
                        ):

                            if self._cancel_requested:

                                file.flush()

                                size = (
                                    self.output.stat().st_size
                                    if self.output.exists()
                                    else 0
                                )

                                self.cancelled.emit(
                                    str(self.output),
                                    written,
                                    size,
                                )

                                return

                            file.write(
                                "".join(chars)
                            )

                            file.write("\n")

                            written += 1

                            if (
                                written % update_every == 0
                                or written == self.total
                            ):

                                percent = int(
                                    written
                                    * 100
                                    / self.total
                                )

                                self.progress.emit(
                                    percent,
                                    written,
                                    self.total,
                                )


                # =================================================
                # PATTERN
                # =================================================

                elif self.mode == "pattern":

                    variable_charsets = []

                    for char in self.template:

                        if char in PATTERN_MAP:

                            variable_charsets.append(
                                PATTERN_MAP[char]
                            )


                    if not variable_charsets:

                        if not self._cancel_requested:

                            file.write(
                                self.template + "\n"
                            )

                            written = 1


                    else:

                        for values in product(
                            *variable_charsets
                        ):

                            if self._cancel_requested:

                                file.flush()

                                size = (
                                    self.output.stat().st_size
                                    if self.output.exists()
                                    else 0
                                )

                                self.cancelled.emit(
                                    str(self.output),
                                    written,
                                    size,
                                )

                                return

                            value_index = 0

                            result = []

                            for char in self.template:

                                if char in PATTERN_MAP:

                                    result.append(
                                        values[
                                            value_index
                                        ]
                                    )

                                    value_index += 1

                                else:

                                    result.append(
                                        char
                                    )

                            file.write(
                                "".join(result)
                            )

                            file.write("\n")

                            written += 1

                            if (
                                written % update_every == 0
                                or written == self.total
                            ):

                                percent = int(
                                    written
                                    * 100
                                    / self.total
                                )

                                self.progress.emit(
                                    percent,
                                    written,
                                    self.total,
                                )


                else:

                    raise ValueError(
                        "Modo de generación desconocido."
                    )


            size = (
                self.output.stat().st_size
                if self.output.exists()
                else 0
            )

            self.finished.emit(
                str(self.output),
                written,
                size,
            )


        except Exception as exc:

            self.error.emit(
                str(exc)
            )


# =========================================================
# MAIN WINDOW
# =========================================================

class WordForgeWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.thread = None
        self.worker = None

        self.setWindowTitle(
            f"RSC WordForge {VERSION}"
        )

        if APP_ICON.exists():
            self.setWindowIcon(
                QIcon(str(APP_ICON))
            )

        self.resize(
            1100,
            800,
        )

        self.setMinimumSize(
            820,
            620,
        )

        self.build_ui()
        self.apply_style()

        self.update_estimate()


    # =====================================================
    # BUILD UI
    # =====================================================

    def build_ui(self):

        scroll = QScrollArea()

        scroll.setWidgetResizable(
            True
        )

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        scroll.setFrameShape(
            QFrame.Shape.NoFrame
        )


        content = QWidget()

        scroll.setWidget(
            content
        )

        self.setCentralWidget(
            scroll
        )


        main_layout = QVBoxLayout(
            content
        )

        main_layout.setContentsMargins(
            34,
            28,
            34,
            28,
        )

        main_layout.setSpacing(
            18
        )


        # -------------------------------------------------
        # HEADER
        # -------------------------------------------------

        header = QHBoxLayout()

        title_box = QVBoxLayout()


        title = QLabel(
            "RSC WordForge"
        )

        title.setObjectName(
            "mainTitle"
        )


        subtitle = QLabel(
            "Advanced Wordlist Generator"
        )

        subtitle.setObjectName(
            "subtitle"
        )


        title_box.addWidget(
            title
        )

        title_box.addWidget(
            subtitle
        )


        header.addLayout(
            title_box
        )

        header.addStretch()


        version = QLabel(
            f"Version {VERSION}"
        )

        version.setObjectName(
            "versionLabel"
        )


        header.addWidget(
            version
        )


        main_layout.addLayout(
            header
        )


        separator = QFrame()

        separator.setFrameShape(
            QFrame.Shape.HLine
        )

        separator.setObjectName(
            "separator"
        )


        main_layout.addWidget(
            separator
        )


        # -------------------------------------------------
        # MODE
        # -------------------------------------------------

        mode_layout = QHBoxLayout()


        mode_label = QLabel(
            "Modo de generación:"
        )


        self.mode_combo = QComboBox()

        self.mode_combo.addItem(
            "Combinaciones",
            "combinations",
        )

        self.mode_combo.addItem(
            "Patrón",
            "pattern",
        )

        self.mode_combo.setMinimumWidth(
            220
        )

        self.mode_combo.currentIndexChanged.connect(
            self.change_mode
        )


        mode_layout.addWidget(
            mode_label
        )

        mode_layout.addWidget(
            self.mode_combo
        )

        mode_layout.addStretch()


        main_layout.addLayout(
            mode_layout
        )


        # -------------------------------------------------
        # MODE STACK
        # -------------------------------------------------

        self.stack = QStackedWidget()


        self.combination_page = (
            self.create_combination_page()
        )

        self.pattern_page = (
            self.create_pattern_page()
        )


        self.stack.addWidget(
            self.combination_page
        )

        self.stack.addWidget(
            self.pattern_page
        )


        main_layout.addWidget(
            self.stack
        )


        # -------------------------------------------------
        # ESTIMATION
        # -------------------------------------------------

        estimate_group = QGroupBox(
            "Estimación"
        )


        estimate_layout = QGridLayout(
            estimate_group
        )


        estimate_layout.setContentsMargins(
            22,
            26,
            22,
            22,
        )

        estimate_layout.setHorizontalSpacing(
            35
        )

        estimate_layout.setVerticalSpacing(
            10
        )


        self.combinations_value = QLabel(
            "0"
        )

        self.combinations_value.setObjectName(
            "estimateValue"
        )


        self.size_value = QLabel(
            "0 B"
        )

        self.size_value.setObjectName(
            "estimateValue"
        )


        self.status_value = QLabel(
            "LISTO"
        )

        self.status_value.setObjectName(
            "safeStatus"
        )


        estimate_layout.addWidget(
            QLabel("Combinaciones"),
            0,
            0,
        )

        estimate_layout.addWidget(
            QLabel("Tamaño estimado"),
            0,
            1,
        )

        estimate_layout.addWidget(
            QLabel("Estado"),
            0,
            2,
        )


        estimate_layout.addWidget(
            self.combinations_value,
            1,
            0,
        )

        estimate_layout.addWidget(
            self.size_value,
            1,
            1,
        )

        estimate_layout.addWidget(
            self.status_value,
            1,
            2,
        )


        main_layout.addWidget(
            estimate_group
        )


        # -------------------------------------------------
        # OUTPUT
        # -------------------------------------------------

        output_group = QGroupBox(
            "Archivo de salida"
        )


        output_layout = QGridLayout(
            output_group
        )


        output_layout.setContentsMargins(
            20,
            24,
            20,
            20,
        )

        output_layout.setHorizontalSpacing(
            12
        )

        output_layout.setVerticalSpacing(
            12
        )


        self.output_edit = QLineEdit()

        self.output_edit.setText(
            str(
                Path.home()
                / "wordlist.txt"
            )
        )


        self.browse_button = QPushButton(
            "Examinar..."
        )

        self.browse_button.clicked.connect(
            self.browse_output
        )


        self.generate_button = QPushButton(
            "Generar Wordlist"
        )

        self.generate_button.setObjectName(
            "primaryButton"
        )

        self.generate_button.clicked.connect(
            self.start_generation
        )


        self.stop_button = QPushButton(
            "Detener"
        )

        self.stop_button.setObjectName(
            "stopButton"
        )

        self.stop_button.setEnabled(
            False
        )

        self.stop_button.clicked.connect(
            self.stop_generation
        )


        output_layout.addWidget(
            self.output_edit,
            0,
            0,
        )

        output_layout.addWidget(
            self.browse_button,
            0,
            1,
        )

        output_layout.addWidget(
            self.generate_button,
            0,
            2,
        )

        output_layout.addWidget(
            self.stop_button,
            0,
            3,
        )


        self.progress_bar = QProgressBar()

        self.progress_bar.setRange(
            0,
            100
        )

        self.progress_bar.setValue(
            0
        )


        output_layout.addWidget(
            self.progress_bar,
            1,
            0,
            1,
            4,
        )


        self.generation_status = QLabel(
            "Listo para generar."
        )

        self.generation_status.setObjectName(
            "infoLabel"
        )


        output_layout.addWidget(
            self.generation_status,
            2,
            0,
            1,
            4,
        )


        main_layout.addWidget(
            output_group
        )


        # -------------------------------------------------
        # FOOTER
        # -------------------------------------------------

        footer = QLabel(
            "Routing • Switching • Cyber    |    "
            "Desarrollado por Eddy Infante M"
        )

        footer.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        footer.setObjectName(
            "footer"
        )


        main_layout.addWidget(
            footer
        )

        main_layout.addStretch()


    # =====================================================
    # COMBINATIONS PAGE
    # =====================================================

    def create_combination_page(self):

        page = QWidget()

        layout = QVBoxLayout(
            page
        )

        layout.setContentsMargins(
            0,
            5,
            0,
            5,
        )


        group = QGroupBox(
            "Generador de combinaciones"
        )


        grid = QGridLayout(
            group
        )

        grid.setContentsMargins(
            22,
            30,
            22,
            26,
        )

        grid.setVerticalSpacing(
            16
        )

        grid.setHorizontalSpacing(
            28
        )


        title = QLabel(
            "Seleccione los conjuntos de caracteres"
        )

        title.setObjectName(
            "sectionLabel"
        )

        grid.addWidget(
            title,
            0,
            0,
            1,
            4,
        )


        self.lowercase_check = QCheckBox(
            "Minúsculas (a-z)"
        )

        self.uppercase_check = QCheckBox(
            "Mayúsculas (A-Z)"
        )

        self.digits_check = QCheckBox(
            "Números (0-9)"
        )

        self.symbols_check = QCheckBox(
            "Caracteres especiales"
        )

        self.custom_check = QCheckBox(
            "Personalizado"
        )


        self.lowercase_check.setChecked(
            True
        )

        self.digits_check.setChecked(
            True
        )


        grid.addWidget(
            self.lowercase_check,
            1,
            0,
            1,
            2,
        )

        grid.addWidget(
            self.uppercase_check,
            1,
            2,
            1,
            2,
        )

        grid.addWidget(
            self.digits_check,
            2,
            0,
            1,
            2,
        )

        grid.addWidget(
            self.symbols_check,
            2,
            2,
            1,
            2,
        )

        grid.addWidget(
            self.custom_check,
            3,
            0,
            1,
            4,
        )


        custom_label = QLabel(
            "Caracteres personalizados"
        )


        self.charset_edit = QLineEdit()

        self.charset_edit.setPlaceholderText(
            "Ejemplo: ñÑáé-_123"
        )

        self.charset_edit.setEnabled(
            False
        )


        grid.addWidget(
            custom_label,
            4,
            0,
        )

        grid.addWidget(
            self.charset_edit,
            4,
            1,
            1,
            3,
        )


        min_label = QLabel(
            "Longitud mínima"
        )


        self.minimum_spin = QSpinBox()

        self.minimum_spin.setRange(
            1,
            64,
        )

        self.minimum_spin.setValue(
            4
        )


        max_label = QLabel(
            "Longitud máxima"
        )


        self.maximum_spin = QSpinBox()

        self.maximum_spin.setRange(
            1,
            64,
        )

        self.maximum_spin.setValue(
            4
        )


        grid.addWidget(
            min_label,
            5,
            0,
        )

        grid.addWidget(
            self.minimum_spin,
            5,
            1,
        )

        grid.addWidget(
            max_label,
            5,
            2,
        )

        grid.addWidget(
            self.maximum_spin,
            5,
            3,
        )


        self.charset_info = QLabel(
            ""
        )

        self.charset_info.setObjectName(
            "infoLabel"
        )


        grid.addWidget(
            self.charset_info,
            6,
            0,
            1,
            4,
        )


        self.lowercase_check.stateChanged.connect(
            self.update_estimate
        )

        self.uppercase_check.stateChanged.connect(
            self.update_estimate
        )

        self.digits_check.stateChanged.connect(
            self.update_estimate
        )

        self.symbols_check.stateChanged.connect(
            self.update_estimate
        )

        self.custom_check.stateChanged.connect(
            self.custom_charset_changed
        )

        self.charset_edit.textChanged.connect(
            self.update_estimate
        )

        self.minimum_spin.valueChanged.connect(
            self.minimum_changed
        )

        self.maximum_spin.valueChanged.connect(
            self.update_estimate
        )


        layout.addWidget(
            group
        )

        return page


    # =====================================================
    # PATTERN PAGE
    # =====================================================

    def create_pattern_page(self):

        page = QWidget()

        layout = QVBoxLayout(
            page
        )

        layout.setContentsMargins(
            0,
            5,
            0,
            5,
        )


        group = QGroupBox(
            "Generador por patrón"
        )


        grid = QGridLayout(
            group
        )

        grid.setContentsMargins(
            22,
            30,
            22,
            26,
        )

        grid.setVerticalSpacing(
            18
        )


        grid.addWidget(
            QLabel("Patrón"),
            0,
            0,
        )


        self.pattern_edit = QLineEdit()

        self.pattern_edit.setPlaceholderText(
            "Ejemplo: @@%%"
        )

        self.pattern_edit.setText(
            "@@%%"
        )

        self.pattern_edit.textChanged.connect(
            self.update_estimate
        )


        grid.addWidget(
            self.pattern_edit,
            0,
            1,
        )


        legend = QLabel(
            "@ = minúscula    "
            ", = mayúscula    "
            "% = número    "
            "^ = símbolo"
        )

        legend.setObjectName(
            "infoLabel"
        )


        grid.addWidget(
            legend,
            1,
            0,
            1,
            2,
        )


        example = QLabel(
            "Ejemplo: @@%% → aa00, aa01, aa02 ... zz99"
        )

        example.setObjectName(
            "infoLabel"
        )


        grid.addWidget(
            example,
            2,
            0,
            1,
            2,
        )


        layout.addWidget(
            group
        )

        return page


    # =====================================================
    # CHARSET
    # =====================================================

    def get_selected_charset(self):

        charset = ""


        if self.lowercase_check.isChecked():
            charset += LOWERCASE


        if self.uppercase_check.isChecked():
            charset += UPPERCASE


        if self.digits_check.isChecked():
            charset += DIGITS


        if self.symbols_check.isChecked():
            charset += SYMBOLS


        if self.custom_check.isChecked():
            charset += self.charset_edit.text()


        return "".join(
            dict.fromkeys(
                charset
            )
        )


    # =====================================================
    # OUTPUT BROWSER
    # =====================================================

    def browse_output(self):

        current = (
            self.output_edit.text().strip()
        )

        if current:

            initial_path = (
                Path(current)
                .expanduser()
            )

        else:

            initial_path = (
                Path.home()
                / "wordlist.txt"
            )


        dialog = QFileDialog(
            self,
            "Guardar wordlist",
        )

        dialog.setOption(
            QFileDialog.Option.DontUseNativeDialog,
            True,
        )

        dialog.setAcceptMode(
            QFileDialog.AcceptMode.AcceptSave
        )

        dialog.setFileMode(
            QFileDialog.FileMode.AnyFile
        )

        dialog.setNameFilters(
            [
                "Archivos de texto (*.txt)",
                "Todos los archivos (*)",
            ]
        )

        dialog.setDirectory(
            str(initial_path.parent)
        )

        dialog.selectFile(
            initial_path.name
        )

        screen = self.screen()

        if screen is not None:

            available = (
                screen.availableGeometry()
            )

            width = min(
                760,
                max(
                    560,
                    int(
                        available.width()
                        * 0.80
                    ),
                ),
            )

            height = min(
                520,
                max(
                    380,
                    int(
                        available.height()
                        * 0.75
                    ),
                ),
            )

            dialog.resize(
                width,
                height,
            )


        if dialog.exec() != QFileDialog.DialogCode.Accepted:

            return


        selected = dialog.selectedFiles()

        if not selected:

            return


        path = Path(
            selected[0]
        )


        if not path.suffix:

            path = path.with_suffix(
                ".txt"
            )


        self.output_edit.setText(
            str(path)
        )


    # =====================================================
    # EVENTS
    # =====================================================

    def change_mode(self):

        self.stack.setCurrentIndex(
            self.mode_combo.currentIndex()
        )

        self.update_estimate()


    def custom_charset_changed(self):

        self.charset_edit.setEnabled(
            self.custom_check.isChecked()
        )

        self.update_estimate()


    def minimum_changed(self):

        minimum = (
            self.minimum_spin.value()
        )


        if self.maximum_spin.value() < minimum:

            self.maximum_spin.setValue(
                minimum
            )


        self.update_estimate()


    # =====================================================
    # ESTIMATE
    # =====================================================

    def get_current_plan(self):

        mode = (
            self.mode_combo.currentData()
        )


        if mode == "combinations":

            minimum = (
                self.minimum_spin.value()
            )

            maximum = (
                self.maximum_spin.value()
            )

            charset = (
                self.get_selected_charset()
            )


            if not charset:

                raise ValueError(
                    "Seleccione al menos un conjunto de caracteres."
                )


            combinations = (
                estimate_combinations(
                    minimum,
                    maximum,
                    charset,
                )
            )


            size = (
                estimate_size_bytes(
                    minimum,
                    maximum,
                    charset,
                )
            )


            return {
                "mode": mode,
                "minimum": minimum,
                "maximum": maximum,
                "charset": charset,
                "template": None,
                "total": combinations,
                "size": size,
            }


        template = (
            self.pattern_edit.text()
        )


        analysis = (
            analyze_pattern(
                template
            )
        )


        return {
            "mode": mode,
            "minimum": None,
            "maximum": None,
            "charset": None,
            "template": template,
            "total": analysis[
                "combinations"
            ],
            "size": analysis[
                "estimated_size"
            ],
        }


    def update_estimate(self):

        try:

            plan = self.get_current_plan()


            self.combinations_value.setText(
                f"{plan['total']:,}"
            )


            self.size_value.setText(
                human_size(
                    plan["size"]
                )
            )


            if plan["mode"] == "combinations":

                self.charset_info.setText(
                    f"Charset activo: "
                    f"{len(plan['charset'])} caracteres"
                )


            self.status_value.setToolTip(
                ""
            )


            if plan["size"] > SAFE_LIMIT_BYTES:

                self.status_value.setText(
                    "ADVERTENCIA"
                )

                self.status_value.setObjectName(
                    "warningStatus"
                )


            else:

                self.status_value.setText(
                    "SEGURO"
                )

                self.status_value.setObjectName(
                    "safeStatus"
                )


            self.status_value.style().unpolish(
                self.status_value
            )

            self.status_value.style().polish(
                self.status_value
            )


        except Exception as exc:

            self.combinations_value.setText(
                "—"
            )

            self.size_value.setText(
                "—"
            )

            self.status_value.setText(
                "REVISAR"
            )

            self.status_value.setObjectName(
                "warningStatus"
            )

            self.status_value.setToolTip(
                str(exc)
            )

            self.status_value.style().unpolish(
                self.status_value
            )

            self.status_value.style().polish(
                self.status_value
            )


    # =====================================================
    # GENERATION
    # =====================================================

    def start_generation(self):

        if self.thread is not None:

            return


        try:

            plan = self.get_current_plan()

        except Exception as exc:

            QMessageBox.warning(
                self,
                "RSC WordForge",
                str(exc),
            )

            return


        output_text = (
            self.output_edit.text().strip()
        )


        if not output_text:

            QMessageBox.warning(
                self,
                "RSC WordForge",
                "Seleccione un archivo de salida.",
            )

            return


        output_path = (
            Path(output_text)
            .expanduser()
            .resolve()
        )


        if output_path.exists():

            answer = QMessageBox.question(
                self,
                "Archivo existente",
                (
                    "El archivo ya existe:\n\n"
                    f"{output_path}\n\n"
                    "¿Desea reemplazarlo?"
                ),
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )


            if answer != QMessageBox.StandardButton.Yes:

                return


        if plan["size"] > SAFE_LIMIT_BYTES:

            answer = QMessageBox.warning(
                self,
                "Wordlist de gran tamaño",
                (
                    "La wordlist solicitada es muy grande.\n\n"
                    f"Combinaciones: {plan['total']:,}\n"
                    f"Tamaño estimado: "
                    f"{human_size(plan['size'])}\n\n"
                    "La generación puede consumir mucho "
                    "tiempo y espacio en disco.\n\n"
                    "¿Desea continuar?"
                ),
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )


            if answer != QMessageBox.StandardButton.Yes:

                return


        self.progress_bar.setValue(
            0
        )

        self.generation_status.setText(
            "Iniciando generación..."
        )


        self.generate_button.setEnabled(
            False
        )

        self.stop_button.setEnabled(
            True
        )

        self.browse_button.setEnabled(
            False
        )

        self.mode_combo.setEnabled(
            False
        )


        self.thread = QThread()


        self.worker = GenerationWorker(
            mode=plan["mode"],
            output=str(output_path),
            minimum=plan["minimum"],
            maximum=plan["maximum"],
            charset=plan["charset"],
            template=plan["template"],
            total=plan["total"],
        )


        self.worker.moveToThread(
            self.thread
        )


        self.thread.started.connect(
            self.worker.run
        )


        self.worker.progress.connect(
            self.on_progress
        )


        self.worker.finished.connect(
            self.on_generation_finished
        )


        self.worker.cancelled.connect(
            self.on_generation_cancelled
        )


        self.worker.error.connect(
            self.on_generation_error
        )


        self.worker.finished.connect(
            self.thread.quit
        )

        self.worker.cancelled.connect(
            self.thread.quit
        )

        self.worker.error.connect(
            self.thread.quit
        )


        self.thread.finished.connect(
            self.cleanup_thread
        )


        self.thread.start()


    def stop_generation(self):

        if self.worker is None:

            return


        self.generation_status.setText(
            "Deteniendo generación..."
        )


        self.stop_button.setEnabled(
            False
        )


        # Se llama directamente sobre el objeto.
        # La bandera es revisada en cada combinación,
        # por lo que no depende de que el event loop
        # del worker pueda procesar otro slot.
        self.worker.cancel()


    @Slot(int, int, int)
    def on_progress(
        self,
        percent,
        written,
        total,
    ):

        self.progress_bar.setValue(
            percent
        )


        self.generation_status.setText(
            f"Generando... "
            f"{written:,} / {total:,} "
            f"({percent}%)"
        )


    @Slot(str, int, int)
    def on_generation_finished(
        self,
        output,
        written,
        size,
    ):

        self.progress_bar.setValue(
            100
        )


        self.generation_status.setText(
            f"Completado: {written:,} entradas • "
            f"{human_size(size)}"
        )


        QMessageBox.information(
            self,
            "RSC WordForge",
            (
                "Wordlist generada correctamente.\n\n"
                f"Archivo:\n{output}\n\n"
                f"Entradas: {written:,}\n"
                f"Tamaño: {human_size(size)}"
            ),
        )


    @Slot(str, int, int)
    def on_generation_cancelled(
        self,
        output,
        written,
        size,
    ):

        self.generation_status.setText(
            f"Generación detenida: "
            f"{written:,} entradas parciales • "
            f"{human_size(size)}"
        )


        QMessageBox.information(
            self,
            "Generación detenida",
            (
                "La generación fue detenida.\n\n"
                "El archivo parcial se conservó.\n\n"
                f"Archivo:\n{output}\n\n"
                f"Entradas generadas: {written:,}\n"
                f"Tamaño parcial: {human_size(size)}"
            ),
        )


    @Slot(str)
    def on_generation_error(
        self,
        message,
    ):

        self.generation_status.setText(
            "Error durante la generación."
        )


        QMessageBox.critical(
            self,
            "RSC WordForge",
            message,
        )


    @Slot()
    def cleanup_thread(self):

        if self.worker is not None:

            self.worker.deleteLater()


        if self.thread is not None:

            self.thread.deleteLater()


        self.worker = None
        self.thread = None


        self.generate_button.setEnabled(
            True
        )

        self.stop_button.setEnabled(
            False
        )

        self.browse_button.setEnabled(
            True
        )

        self.mode_combo.setEnabled(
            True
        )


    # =====================================================
    # STYLE
    # =====================================================

    def apply_style(self):

        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #050b11;
            }

            QScrollArea {
                background-color: #050b11;
                border: none;
            }

            QScrollArea > QWidget > QWidget {
                background-color: #050b11;
            }

            QWidget {
                color: #dce8f2;
                font-family: "DejaVu Sans";
                font-size: 14px;
            }

            QLabel#mainTitle {
                color: #00a8ff;
                font-size: 30px;
                font-weight: 800;
            }

            QLabel#subtitle {
                color: #8799a8;
                font-size: 13px;
            }

            QLabel#versionLabel {
                color: #ff3b48;
                font-weight: 700;
            }

            QLabel#footer {
                color: #6f8291;
                font-size: 12px;
                padding-top: 8px;
            }

            QLabel#infoLabel {
                color: #8195a5;
                font-size: 12px;
            }

            QLabel#sectionLabel {
                color: #58d8ff;
                font-size: 14px;
                font-weight: 700;
            }

            QLabel#estimateValue {
                color: #58d8ff;
                font-size: 21px;
                font-weight: 700;
            }

            QLabel#safeStatus {
                color: #45d483;
                font-size: 17px;
                font-weight: 800;
            }

            QLabel#warningStatus {
                color: #ffb347;
                font-size: 17px;
                font-weight: 800;
            }

            QFrame#separator {
                color: #173247;
            }

            QGroupBox {
                background-color: #09131d;
                border: 1px solid #173247;
                border-radius: 10px;
                margin-top: 12px;
                padding-top: 12px;
                font-weight: 700;
            }

            QGroupBox::title {
                color: #58d8ff;
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 7px;
            }

            QLineEdit,
            QComboBox,
            QSpinBox {
                background-color: #02070c;
                border: 1px solid #21445d;
                border-radius: 6px;
                padding: 9px;
                min-height: 20px;
            }

            QLineEdit:focus,
            QComboBox:focus,
            QSpinBox:focus {
                border: 1px solid #00a8ff;
            }

            QLineEdit:disabled {
                color: #52616c;
                background-color: #071018;
            }

            QCheckBox {
                spacing: 9px;
                padding: 7px 4px;
            }

            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border: 1px solid #31566f;
                border-radius: 4px;
                background: #02070c;
            }

            QCheckBox::indicator:checked {
                background: #00a8ff;
                border: 1px solid #58d8ff;
            }

            QPushButton {
                background-color: #0b1c29;
                border: 1px solid #21445d;
                border-radius: 7px;
                padding: 11px 18px;
                font-weight: 700;
            }

            QPushButton:hover {
                border: 1px solid #00a8ff;
            }

            QPushButton#primaryButton {
                background-color: #00a8ff;
                color: #00101b;
                border: 1px solid #00a8ff;
            }

            QPushButton#primaryButton:hover {
                background-color: #58d8ff;
            }

            QPushButton#stopButton {
                background-color: #331016;
                color: #ff6571;
                border: 1px solid #7c2630;
            }

            QPushButton#stopButton:enabled:hover {
                background-color: #4a141d;
                border: 1px solid #ff334f;
            }

            QPushButton#stopButton:disabled {
                color: #66535a;
                border: 1px solid #35272b;
                background-color: #171014;
            }

            QProgressBar {
                background-color: #02070c;
                border: 1px solid #21445d;
                border-radius: 6px;
                min-height: 22px;
                text-align: center;
                color: #dce8f2;
            }

            QProgressBar::chunk {
                background-color: #00a8ff;
                border-radius: 5px;
            }

            QScrollBar:vertical {
                background: #050b11;
                width: 13px;
                margin: 0;
            }

            QScrollBar::handle:vertical {
                background: #21445d;
                min-height: 30px;
                border-radius: 6px;
            }

            QScrollBar::handle:vertical:hover {
                background: #00a8ff;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }
            """
        )


def main():

    app = QApplication(
        sys.argv
    )

    app.setApplicationName(
        "RSC WordForge"
    )

    if APP_ICON.exists():
        app.setWindowIcon(
            QIcon(str(APP_ICON))
        )

    app.setFont(
        QFont(
            "DejaVu Sans",
            10,
        )
    )

    window = WordForgeWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()
