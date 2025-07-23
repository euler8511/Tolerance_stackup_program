# -*- coding: utf-8 -*-
"""
Created on Sat Mar 15 17:56:11 2025

@author: ghchoi
"""

import sys
import random
import numpy as np
from copy import deepcopy
from PyQt5 import uic
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QOpenGLWidget, QPushButton, QLineEdit, QListView, QDialog, QMessageBox
)
from PyQt5.QtGui import QStandardItemModel, QStandardItem
from PyQt5.QtCore import QModelIndex, QEvent
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *


class OpenGLWidget(QOpenGLWidget):
    def __init__(self, parent=None):
        super(OpenGLWidget, self).__init__(parent)
        # 점 데이터: 각 항목은 (part_name, point_num, x, y, z)
        # 최적화를 위해 좌표는 별도의 NumPy 배열로 저장 (동적으로 쌓임)
        self.points = []  
        self.coordinates = np.empty((0, 3), dtype=np.float32)  # x,y,z 값만 저장
        self.info = []  # 각 좌표에 대응하는 (part_name, point_num)
        self.xRot = 0  
        self.yRot = 0  
        self.lastMousePos = None  
        self.zoom_factor = -2000  
        self.min_zoom = -5000  
        self.max_zoom = -50  
        # 부품별 좌표 데이터 (넘파이 배열로 저장)
        self.part_data = {}  
        self.part_colors = {}  # 부품별 색상 저장

    def initializeGL(self):
        glEnable(GL_DEPTH_TEST)
        glClearColor(1.0, 1.0, 1.0, 1.0)
        glEnable(GL_POINT_SMOOTH)
        glPointSize(5)
        # GLUT는 main에서 한 번만 초기화하도록 함

    def resizeGL(self, w, h):
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        aspect = w / h if h != 0 else 1
        gluPerspective(45, aspect, 20, 50000.0)
        glMatrixMode(GL_MODELVIEW)

    def paintGL(self):
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        glTranslatef(0.0, 0.0, self.zoom_factor)
        glRotatef(self.xRot, 1, 0, 0)
        glRotatef(self.yRot, 0, 1, 0)

        self.draw_axes()
        self.draw_points()
        self.draw_point_labels()

    def draw_axes(self):
        glLineWidth(2)
        glBegin(GL_LINES)
        # X축 (빨강)
        glColor3f(1, 0, 0)
        glVertex3f(-50, 0, 0)
        glVertex3f(50, 0, 0)
        # Y축 (초록)
        glColor3f(0, 1, 0)
        glVertex3f(0, -50, 0)
        glVertex3f(0, 50, 0)
        # Z축 (파랑)
        glColor3f(0, 0, 1)
        glVertex3f(0, 0, -50)
        glVertex3f(0, 0, 50)
        glEnd()

    def draw_points(self):
        glBegin(GL_POINTS)
        for (part_name, point_num), (x, y, z) in zip(self.info, self.coordinates):
            if part_name not in self.part_colors:
                self.part_colors[part_name] = self.generate_color()
            glColor3f(*self.part_colors[part_name])
            glVertex3f(x, y, z)
        glEnd()

    def draw_point_labels(self):
        glColor3f(0.0, 0.0, 0.0)
        for (part_name, point_num), (x, y, z) in zip(self.info, self.coordinates):
            label = f"{point_num}"
            glRasterPos3f(x, y, z)
            for char in label:
                glutBitmapCharacter(GLUT_BITMAP_HELVETICA_12, ord(char))

    def generate_color(self):
        while True:
            r = random.uniform(0.2, 0.8)
            g = random.uniform(0.2, 0.8)
            b = random.uniform(0.2, 0.8)
            if (r, g, b) != (1.0, 1.0, 1.0):
                return (r, g, b)

    def add_point(self, part_name, point_num, x, y, z):
        # 업데이트: 넘파이 배열에 새 좌표 추가
        self.points.append((part_name, point_num, x, y, z))
        self.coordinates = np.vstack([self.coordinates, np.array([[x, y, z]], dtype=np.float32)])
        self.info.append((part_name, point_num))
        # 부품별 데이터도 넘파이 배열로 관리 (열: [point_num, x, y, z])
        if part_name not in self.part_data:
            self.part_data[part_name] = np.array([[point_num, x, y, z]], dtype=object)
        else:
            arr = self.part_data[part_name].tolist()
            arr.append([point_num, x, y, z])
            self.part_data[part_name] = np.array(arr, dtype=object)
        self.update()

    def remove_point(self, part_name, point_num):
        # points 리스트와 넘파이 배열 모두 갱신
        new_points = []
        new_coords = []
        new_info = []
        for (p, n, x, y, z) in self.points:
            if not (p == part_name and n == point_num):
                new_points.append((p, n, x, y, z))
                new_coords.append([x, y, z])
                new_info.append((p, n))
        self.points = new_points
        self.coordinates = np.array(new_coords, dtype=np.float32) if new_coords else np.empty((0, 3), dtype=np.float32)
        self.info = new_info
        # 부품별 데이터 갱신
        if part_name in self.part_data:
            arr = self.part_data[part_name].tolist()
            arr = [point for point in arr if point[0] != point_num]
            if arr:
                self.part_data[part_name] = np.array(arr, dtype=object)
            else:
                del self.part_data[part_name]
        self.update()

    def mousePressEvent(self, event):
        self.lastMousePos = event.pos()

    def mouseMoveEvent(self, event):
        if self.lastMousePos is not None:
            dx = event.x() - self.lastMousePos.x()
            dy = event.y() - self.lastMousePos.y()
            self.xRot += dy * 0.5
            self.yRot += dx * 0.5
            self.update()
        self.lastMousePos = event.pos()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        zoom_speed = 50
        if delta > 0:
            if self.zoom_factor + zoom_speed <= self.max_zoom:
                self.zoom_factor += zoom_speed
        else:
            if self.zoom_factor - zoom_speed >= self.min_zoom:
                self.zoom_factor -= zoom_speed
        self.update()


class PinHoleDialog(QDialog):
    def __init__(self, parent=None, initial_values=None):
        super().__init__(parent)
        self.setWindowTitle("Pin_Hole Input")
        self.name_ = ''
        self.move_dir_ = ''
        self.pin_size_ = 0.0
        self.pin_size_tol_plus_ = 0.0
        self.pin_size_tol_minus_ = 0.0
        self.hole_size_ = 0.0
        self.hole_size_tol_plus_ = 0.0
        self.hole_size_tol_minus_ = 0.0
        self.positional_tol_plus_ = 0.0
        self.positional_tol_minus_ = 0.0
        self.position_dist_list_ = ''
        self.assembly_dist_list_ = ''

        ui_file = "pin_hole_popup.ui"
        try:
            self.ui = uic.loadUi(ui_file, self)
        except Exception as e:
            print(f"UI 파일({ui_file}) 로딩 오류: {e}")

        if initial_values is not None:
            self.name.setPlainText(initial_values.get('name', ''))
            self.pin_size.setPlainText(str(initial_values.get('pin_size', '0.0')))
            self.pin_size_tol_plus.setPlainText(str(initial_values.get('pin_size_tol_plus', '0.0')))
            self.pin_size_tol_minus.setPlainText(str(initial_values.get('pin_size_tol_minus', '0.0')))
            self.hole_size.setPlainText(str(initial_values.get('hole_size', '0.0')))
            self.hole_size_tol_plus.setPlainText(str(initial_values.get('hole_size_tol_plus', '0.0')))
            self.hole_size_tol_minus.setPlainText(str(initial_values.get('hole_size_tol_minus', '0.0')))
            self.positional_tol_plus.setPlainText(str(initial_values.get('positional_tol_plus', '0.0')))
            self.positional_tol_minus.setPlainText(str(initial_values.get('positional_tol_minus', '0.0')))
            self.position_dist_list.setCurrentText(initial_values.get('position_dist_list', ''))
            self.assembly_dist_list.setCurrentText(initial_values.get('assembly_dist_list', ''))
            self.move_dir.setCurrentText(initial_values.get('move_dir', ''))

    def get_input(self):
        try:
            self.name_ = self.name.toPlainText()
            self.move_dir_ = self.move_dir.currentText()
            self.pin_size_ = float(self.pin_size.toPlainText())
            self.pin_size_tol_plus_ = float(self.pin_size_tol_plus.toPlainText())
            self.pin_size_tol_minus_ = float(self.pin_size_tol_minus.toPlainText())
            self.hole_size_ = float(self.hole_size.toPlainText())
            self.hole_size_tol_plus_ = float(self.hole_size_tol_plus.toPlainText())
            self.hole_size_tol_minus_ = float(self.hole_size_tol_minus.toPlainText())
            self.positional_tol_plus_ = float(self.positional_tol_plus.toPlainText())
            self.positional_tol_minus_ = float(self.positional_tol_minus.toPlainText())
            self.position_dist_list_ = self.position_dist_list.currentText()
            self.assembly_dist_list_ = self.assembly_dist_list.currentText()
            print("입력된 name:", self.name_)
            print("입력된 move direction:", self.move_dir_)
            print("입력된 pin_size:", self.pin_size_)
            print("입력된 hole_size:", self.hole_size_)
            print("입력된 position_distribution:", self.position_dist_list_)
            print("입력된 assembly shift distribution:", self.assembly_dist_list_)
        except ValueError:
            print("유효한 값을 입력하세요!")
            return


class TolDialog(QDialog):
    def __init__(self, parent=None, initial_values=None, points=None):
        super().__init__(parent)
        self.setWindowTitle("Tolerance Input")
        self.tol_name_ = ''
        self.tol_move_dir_ = ''
        self.tol_plus_ = 0.0
        self.tol_minus_ = 0.0
        self.tol_dist_list_ = ''
        self.point_link_ = ''

        ui_file = "Tol.ui"
        try:
            self.ui = uic.loadUi(ui_file, self)
        except Exception as e:
            print(f"UI 파일({ui_file}) 로딩 오류: {e}")

        self.points = points if points is not None else []
        self.point_link.addItem("NA", "NA")
        for val in self.points:
            self.point_link.addItem(val["point"], val["point"])
        self.point_link.setCurrentIndex(0)

        if initial_values is not None:
            self.tol_name.setPlainText(initial_values.get('name', ''))
            self.tol_move_dir.setCurrentText(initial_values.get('move_dir', ''))
            self.tol_plus.setPlainText(str(initial_values.get('tol_plus', '0.0')))
            self.tol_minus.setPlainText(str(initial_values.get('tol_minus', '0.0')))
            self.tol_dist_list.setCurrentText(initial_values.get('tol_dist_list', ''))
            self.point_link.setCurrentText(initial_values.get('point_link', ''))

    def get_input(self):
        try:
            self.tol_name_ = self.tol_name.toPlainText()
            self.tol_move_dir_ = self.tol_move_dir.currentText()
            self.tol_plus_ = float(self.tol_plus.toPlainText())
            self.tol_minus_ = float(self.tol_minus.toPlainText())
            self.tol_dist_list_ = self.tol_dist_list.currentText()
            self.point_link_ = self.point_link.currentText()
            print("입력된 tol_name:", self.tol_name_)
            print("입력된 tol_plus:", self.tol_plus_)
            print("입력된 tol_minus:", self.tol_minus_)
            print("입력된 tol_dist_list_:", self.tol_dist_list_)
            print("입력된 point_link:", self.point_link_)
        except ValueError:
            print("유효한 값을 입력하세요!")
            return


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        ui_mainwindow = "Mainwindow.ui"
        try:
            self.ui_main = uic.loadUi(ui_mainwindow, self)
        except Exception as e:
            print(f"UI 파일({ui_mainwindow}) 로딩 오류: {e}")

        self.point_i = 0  
        self.selected_row = None  

        self.model1 = QStandardItemModel(self)   # 전체 점 리스트
        self.model2 = QStandardItemModel(self)   # 부품 목록 (listview_1)
        self.model3 = QStandardItemModel(self)   # listview_2: 기본 점 이름 목록
        self.model4 = QStandardItemModel(self)   # listview_3: 이동된 점 목록

        self.listview_main.setModel(self.model1)
        self.listview_1.setModel(self.model2)
        self.listview_2.setModel(self.model3)
        self.listview_3.setModel(self.model4)

        self.listview_2.installEventFilter(self)
        self.listview_3.installEventFilter(self)

        # 점 데이터: {'name': part_name, 'point': point_num, 'x':, 'y':, 'z': }
        self.points = []
        self.sixway_po_li = []
        self.move_po_li = []
        self.sixway_total = {}
        self.point_tol_cal_order = []

        layout = QVBoxLayout()
        self.opengl_widget = OpenGLWidget()
        layout.addWidget(self.opengl_widget)
        self.coord_widget.setLayout(layout)
        self.part_data = self.opengl_widget.part_data

        self.part_groups = {}     # 부품별 listview 상태
        self.pin_hole_data = {}   # 핀/홀 입력 데이터
        self.tol_data = {}        # 일반 tolerance 입력 데이터
        self.current_part = None

        # 시그널 연결
        self.add_button.clicked.connect(self.add_point)
        self.listview_main.clicked.connect(self.edit_point_main)
        self.update_button.clicked.connect(self.update_part_data)
        self.remove_button.clicked.connect(self.remove_selected_point)
        self.listview_1.clicked.connect(self.on_listview1_clicked)
        self.add_pin_hole.clicked.connect(self.show_input_pin_hole)
        self.add_tol.clicked.connect(self.show_input_tol)
        self.remove_pin_hole.clicked.connect(self.remove_pin_hole_func)
        self.remove_tol.clicked.connect(self.remove_tol_func)
        self.tol_calc_button.clicked.connect(self.tol_cal_sixway)
        self.right_add_button.clicked.connect(self.move_item_to_listview3)
        self.left_add_button.clicked.connect(self.move_item_to_listview2)
        self.listview_2.clicked.connect(lambda: self.listview_3.clearSelection())
        self.listview_3.clicked.connect(lambda: self.listview_2.clearSelection())
        self.listview_2.doubleClicked.connect(self.edit_pin_hole_tol)
        self.listview_3.doubleClicked.connect(self.edit_pin_hole_tol)
        self.update_ROI_points_list()

    def get_selected_item_and_list(self):
        """
        공통 로직: 부품(listview_1)과 점(listview_2 또는 listview_3) 선택 정보를 반환
        반환: (part_text, base_text, list_name, selected_model)
        """
        indexes1 = self.listview_1.selectedIndexes()
        indexes2 = self.listview_2.selectedIndexes()
        indexes3 = self.listview_3.selectedIndexes()
        if indexes1:
            selected_index_part = indexes1[0]
            part_text = self.model2.item(selected_index_part.row()).text()
        else:
            part_text = None

        if indexes2:
            selected_index = indexes2[0]
            selected_model = self.model3
            list_name = 'listview_2'
        elif indexes3:
            selected_index = indexes3[0]
            selected_model = self.model4
            list_name = 'listview_3'
        else:
            return None, None, None, None

        current_text = selected_model.item(selected_index.row()).text()
        base_text = current_text.split('[')[0].strip() if '[' in current_text else current_text
        return part_text, base_text, list_name, selected_model

    def get_part_for_point(self, point):
        """해당 point가 속한 부품명을 반환 (move_po_li에서 검색)"""
        for part_dict in self.move_po_li:
            for part, points in part_dict.items():
                if point in points:
                    return part
        return None

    def remove_pin_hole_func(self):
        indexes2 = self.listview_2.selectedIndexes()
        indexes3 = self.listview_3.selectedIndexes()
        if not indexes2 and not indexes3:
            print("삭제할 항목을 선택하세요!")
            return

        if indexes2:
            index = indexes2[0]
            item = self.model3.item(index.row())
            list_name = 'listview_2'
        else:
            index = indexes3[0]
            item = self.model4.item(index.row())
            list_name = 'listview_3'

        current_text = item.text()
        if '[' in current_text:
            base_text = current_text.split('[')[0].strip()
            item.setText(base_text)
            if base_text in self.pin_hole_data:
                del self.pin_hole_data[base_text]
            if self.current_part:
                try:
                    idx = self.part_groups[self.current_part][list_name].index(current_text)
                    self.part_groups[self.current_part][list_name][idx] = base_text
                except ValueError:
                    pass
            print(f"핀/홀 정보 제거됨: {base_text}")
        else:
            print("선택된 항목에는 제거할 핀/홀 정보가 없습니다.")

    def remove_tol_func(self):
        indexes2 = self.listview_2.selectedIndexes()
        indexes3 = self.listview_3.selectedIndexes()
        if not indexes2 and not indexes3:
            print("삭제할 항목을 선택하세요!")
            return

        if indexes2:
            index = indexes2[0]
            item = self.model3.item(index.row())
            list_name = 'listview_2'
        else:
            index = indexes3[0]
            item = self.model4.item(index.row())
            list_name = 'listview_3'

        current_text = item.text()
        if '[' in current_text:
            base_text = current_text.split('[')[0].strip()
            item.setText(base_text)
            if base_text in self.tol_data:
                del self.tol_data[base_text]
            if self.current_part:
                try:
                    idx = self.part_groups[self.current_part][list_name].index(current_text)
                    self.part_groups[self.current_part][list_name][idx] = base_text
                except ValueError:
                    pass
            print(f"tol 정보 제거됨: {base_text}")
        else:
            print("선택된 항목에는 제거할 tol 정보가 없습니다.")

    def edit_pin_hole_tol(self, index: QModelIndex):
        sender = self.sender()
        if sender == self.listview_2:
            selected_model = self.model3
            list_name = 'listview_2'
        elif sender == self.listview_3:
            selected_model = self.model4
            list_name = 'listview_3'
        else:
            return

        item = selected_model.item(index.row())
        current_text = item.text()
        base_text = current_text.split('[')[0].strip() if '[' in current_text else current_text

        if base_text in self.pin_hole_data:
            initial_values = self.pin_hole_data[base_text]
            dialog = PinHoleDialog(self, initial_values=initial_values)
            if dialog.exec_() == QDialog.Accepted:
                dialog.get_input()
                updated_text = f"{base_text} [Pin: {dialog.pin_size_}, Hole: {dialog.hole_size_}]"
                item.setText(updated_text)
                self.pin_hole_data[base_text] = {
                    'name': dialog.name_,
                    'move_dir': dialog.move_dir_,
                    'pin_size': dialog.pin_size_,
                    'pin_size_tol_plus': dialog.pin_size_tol_plus_,
                    'pin_size_tol_minus': dialog.pin_size_tol_minus_,
                    'hole_size': dialog.hole_size_,
                    'hole_size_tol_plus': dialog.hole_size_tol_plus_,
                    'hole_size_tol_minus': dialog.hole_size_tol_minus_,
                    'positional_tol_plus': dialog.positional_tol_plus_,
                    'positional_tol_minus': dialog.positional_tol_minus_,
                    'position_dist_list': dialog.position_dist_list_,
                    'assembly_dist_list': dialog.assembly_dist_list_
                }
                print("Edited pin_hole_data:", self.pin_hole_data)
                if self.current_part in self.part_groups:
                    group = self.part_groups[self.current_part][list_name]
                    for idx, val in enumerate(group):
                        if val.startswith(base_text):
                            group[idx] = updated_text
                            break
        elif base_text in self.tol_data:
            initial_values = self.tol_data[base_text]
            dialog_tol = TolDialog(self, initial_values=initial_values, points=self.points)
            if dialog_tol.exec_() == QDialog.Accepted:
                dialog_tol.get_input()
                updated_text = f"{base_text} [Move dir: {dialog_tol.tol_move_dir_}, Tol: {dialog_tol.tol_plus_}, {dialog_tol.tol_minus_}, Point link: {dialog_tol.point_link_}]"
                item.setText(updated_text)
                self.tol_data[base_text] = {
                    'name': dialog_tol.tol_name_,
                    'move_dir': dialog_tol.tol_move_dir_,
                    'tol_plus': dialog_tol.tol_plus_,
                    'tol_minus': dialog_tol.tol_minus_,
                    'tol_dist_list': dialog_tol.tol_dist_list_,
                    'point_link': dialog_tol.point_link_
                }
                print("Edited tol_data:", self.tol_data)
                if self.current_part in self.part_groups:
                    group = self.part_groups[self.current_part][list_name]
                    for idx, val in enumerate(group):
                        if val.startswith(base_text):
                            group[idx] = updated_text
                            break

    def update_part_list(self):
        self.model2.clear()
        for partname in self.opengl_widget.part_data.keys():
            item = QStandardItem(partname)
            item.setEditable(False)
            self.model2.appendRow(item)

    def on_listview1_clicked(self, index: QModelIndex):
        part_name = self.model2.item(index.row()).text()
        self.current_part = part_name
        if part_name not in self.part_groups:
            self.part_groups[part_name] = {
                'listview_2': [pt[0] for pt in self.opengl_widget.part_data.get(part_name, [])],
                'listview_3': []
            }
        self.model3.clear()
        for item_text in self.part_groups[part_name]['listview_2']:
            it = QStandardItem(item_text)
            it.setEditable(False)
            self.model3.appendRow(it)
        self.model4.clear()
        for item_text in self.part_groups[part_name]['listview_3']:
            it = QStandardItem(item_text)
            it.setEditable(False)
            self.model4.appendRow(it)

    def move_item_to_listview3(self):
        indexes = self.listview_2.selectedIndexes()
        if indexes and self.current_part:
            index = indexes[0]
            item_text = self.model3.item(index.row()).text()
            self.model3.takeRow(index.row())
            new_item = QStandardItem(item_text)
            new_item.setEditable(False)
            self.model4.appendRow(new_item)
            self.part_groups[self.current_part]['listview_2'].remove(item_text)
            self.part_groups[self.current_part]['listview_3'].append(item_text)
        print(self.part_groups)

    def move_item_to_listview2(self):
        indexes = self.listview_3.selectedIndexes()
        if indexes and self.current_part:
            index = indexes[0]
            item_text = self.model4.item(index.row()).text()
            self.model4.takeRow(index.row())
            new_item = QStandardItem(item_text)
            new_item.setEditable(False)
            self.model3.appendRow(new_item)
            self.part_groups[self.current_part]['listview_3'].remove(item_text)
            self.part_groups[self.current_part]['listview_2'].append(item_text)
        print(self.part_groups)

    def eventFilter(self, source, event):
        if event.type() == QEvent.FocusIn:
            if source == self.listview_2:
                self.listview_3.setEnabled(False)
            elif source == self.listview_3:
                self.listview_2.setEnabled(False)
        elif event.type() == QEvent.FocusOut:
            if source == self.listview_2:
                self.listview_3.setEnabled(True)
            elif source == self.listview_3:
                self.listview_2.setEnabled(True)
        if source == self.ROI_point1 and event.type() == QEvent.MouseButtonPress:
            self.update_ROI_points_list()
        if source == self.ROI_point2 and event.type() == QEvent.MouseButtonPress:
            self.update_ROI_points_list()
        return super(MainWindow, self).eventFilter(source, event)

    def add_point(self):
        self.point_i += 1
        point_num = f'Point{self.point_i}'
        try:
            part_name = self.partname_input.text()
            x = float(self.x_input.text())
            y = float(self.y_input.text())
            z = float(self.z_input.text())
        except ValueError:
            QMessageBox.warning(self, "입력 오류", "유효한 숫자를 입력하세요!")
            return

        self.opengl_widget.add_point(part_name, point_num, x, y, z)
        part = {
            'name': part_name,
            'point': point_num,
            'x': x,
            'y': y,
            'z': z
        }
        self.points.append(part)
        self.add_point_to_list_main(part)
        self.update_part_list()

        if self.current_part == part_name:
            new_points = [p[0] for p in self.opengl_widget.part_data.get(part_name, [])]
            existing_lv3 = self.part_groups.get(part_name, {}).get('listview_3', [])
            self.part_groups[part_name] = {
                'listview_2': new_points,
                'listview_3': existing_lv3
            }
            self.model3.clear()
            for pt in new_points:
                it = QStandardItem(pt)
                it.setEditable(False)
                self.model3.appendRow(it)

    def add_point_to_list_main(self, part):
        text = f"{part['name']} : {part['point']} (X={part['x']}, Y={part['y']}, Z={part['z']})"
        item = QStandardItem(text)
        item.setEditable(False)
        self.model1.appendRow(item)

    def edit_point_main(self, index: QModelIndex):
        row = index.row()
        if row < 0 or row >= len(self.points):
            return
        self.selected_row = row
        selected_point = self.points[row]
        self.partname_input.setText(selected_point["name"])
        self.x_input.setText(str(selected_point["x"]))
        self.y_input.setText(str(selected_point["y"]))
        self.z_input.setText(str(selected_point["z"]))

    def update_part_data(self):
        if self.selected_row is None:
            return
        try:
            new_partname = self.partname_input.text()
            new_x = float(self.x_input.text())
            new_y = float(self.y_input.text())
            new_z = float(self.z_input.text())
        except ValueError:
            QMessageBox.warning(self, "입력 오류", "유효한 숫자를 입력하세요!")
            return

        selected_part = self.points[self.selected_row]["name"]
        if selected_part in self.part_data:
            for i, point in enumerate(self.part_data[selected_part]):
                if point[0] == self.points[self.selected_row]["point"]:
                    self.part_data[selected_part][i] = [new_partname, new_x, new_y, new_z]
        self.points[self.selected_row]["name"] = new_partname
        self.points[self.selected_row]["x"] = new_x
        self.points[self.selected_row]["y"] = new_y
        self.points[self.selected_row]["z"] = new_z
        updated_text = f"{new_partname} : {self.points[self.selected_row]['point']} (X={new_x}, Y={new_y}, Z={new_z})"
        self.model1.item(self.selected_row).setText(updated_text)
        for i, (part_name, point_num, x, y, z) in enumerate(self.opengl_widget.points):
            if part_name == selected_part and point_num == self.points[self.selected_row]["point"]:
                self.opengl_widget.points[i] = (new_partname, point_num, new_x, new_y, new_z)
        self.opengl_widget.update()
        print(self.part_data)

    def remove_selected_point(self):
        if self.selected_row is None:
            return
        selected_point = self.points.pop(self.selected_row)
        self.opengl_widget.remove_point(selected_point["name"], selected_point["point"])
        self.model1.removeRow(self.selected_row)
        self.selected_row = None
        self.update_part_list()

    def show_input_pin_hole(self):
        part_text, base_text, list_name, selected_model = self.get_selected_item_and_list()
        if not part_text or not base_text:
            print("포인트를 선택하세요!")
            return

        dialog = PinHoleDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            dialog.get_input()
            try:
                updated_text = f"{base_text} [Pin: {dialog.pin_size_}, Hole: {dialog.hole_size_}]"
                # 갱신된 텍스트로 표시
                selected_model.item(selected_model.currentIndex().row()).setText(updated_text)
                # 좌표 검색 시, point 번호가 정확히 일치하는지 확인 (== 사용)
                coord = [x for x in self.part_data[part_text] if x[0] == base_text]
                if not coord:
                    print("해당 점의 좌표를 찾지 못했습니다.")
                    return
                self.pin_hole_data[base_text] = {
                    'name': dialog.name_,
                    'x': coord[0][1],
                    'y': coord[0][2],
                    'z': coord[0][3],
                    'move_dir': dialog.move_dir_,
                    'pin_size': dialog.pin_size_,
                    'pin_size_tol_plus': dialog.pin_size_tol_plus_,
                    'pin_size_tol_minus': dialog.pin_size_tol_minus_,
                    'hole_size': dialog.hole_size_,
                    'hole_size_tol_plus': dialog.hole_size_tol_plus_,
                    'hole_size_tol_minus': dialog.hole_size_tol_minus_,
                    'positional_tol_plus': dialog.positional_tol_plus_,
                    'positional_tol_minus': dialog.positional_tol_minus_,
                    'position_dist_list': dialog.position_dist_list_,
                    'assembly_dist_list': dialog.assembly_dist_list_
                }
                print("Stored pin_hole_data:", self.pin_hole_data)
                if self.current_part in self.part_groups:
                    try:
                        idx = self.part_groups[self.current_part][list_name].index(base_text)
                        self.part_groups[self.current_part][list_name][idx] = updated_text
                    except ValueError:
                        self.part_groups[self.current_part][list_name].append(updated_text)
                print("Updated part_groups:", self.part_groups)
                self.update_ROI_points_list()
            except AttributeError:
                print('입력값 문제 발생')

    def show_input_tol(self):
        part_text, base_text, list_name, selected_model = self.get_selected_item_and_list()
        if not part_text or not base_text:
            print("포인트를 선택하세요!")
            return

        dialog_tol = TolDialog(self, points=self.points)
        if dialog_tol.exec_() == QDialog.Accepted:
            dialog_tol.get_input()
            try:
                updated_text = f"{base_text} [Move dir: {dialog_tol.tol_move_dir_}, Tol: {dialog_tol.tol_plus_}, {dialog_tol.tol_minus_}, Point link: {dialog_tol.point_link_}]"
                selected_model.item(selected_model.currentIndex().row()).setText(updated_text)
                coord = [x for x in self.part_data[part_text] if x[0] == base_text]
                if not coord:
                    print("해당 점의 좌표를 찾지 못했습니다.")
                    return
                self.tol_data[base_text] = {
                    'name': dialog_tol.tol_name_,
                    'x': coord[0][1],
                    'y': coord[0][2],
                    'z': coord[0][3],
                    'move_dir': dialog_tol.tol_move_dir_,
                    'tol_plus': dialog_tol.tol_plus_,
                    'tol_minus': dialog_tol.tol_minus_,
                    'tol_dist_list': dialog_tol.tol_dist_list_,
                    'point_link': dialog_tol.point_link_
                }
                print("Stored tol_data:", self.tol_data)
                if self.current_part in self.part_groups:
                    try:
                        idx = self.part_groups[self.current_part][list_name].index(base_text)
                        self.part_groups[self.current_part][list_name][idx] = updated_text
                    except ValueError:
                        self.part_groups[self.current_part][list_name].append(updated_text)
                print("Updated part_groups:", self.part_groups)
                self.update_ROI_points_list()
            except AttributeError:
                print('입력값 문제 발생')

    def update_ROI_points_list(self):
        self.ROI_point1.clear()
        self.ROI_point1.addItem("NA", "NA")
        for val in self.points:
            self.ROI_point1.addItem(val["point"], val["point"])
        self.ROI_point2.clear()
        self.ROI_point2.addItem("NA", "NA")
        for val in self.points:
            self.ROI_point2.addItem(val["point"], val["point"])

    def tol_cal_sixway(self):
        # 초기화: 누적합 계산을 위한 리스트 초기화
        self.sixway_po_li = []
        self.move_po_li = []
        print('=================================')
        print(self.part_data)
        print('=================================')
        print(self.part_groups)
        print('=================================')
        print(self.tol_data)
        print('=================================')
        print(self.pin_hole_data)

        # 부품별 기본 점과 이동점 목록 생성
        for part in self.part_groups.keys():
            points_lv2 = [x.split()[0] for x in self.part_groups[part]['listview_2']]
            points_lv3 = [x.split()[0] for x in self.part_groups[part]['listview_3']]
            self.sixway_po_li.append({part: points_lv2})
            self.move_po_li.append({part: points_lv3})

        # 각 부품에 대해 sixway tolerance 계산 (6방향: [X+, Y+, Z+, X-, Y-, Z-])
        for part_dict in self.sixway_po_li:
            part = list(part_dict.keys())[0]
            point_list = part_dict[part]
            sixway_tol = np.zeros(6, dtype=np.float64)
            for point in point_list:
                if point in self.tol_data:
                    move_dir = self.tol_data[point]['move_dir']
                    if move_dir == 'X':
                        sixway_tol[0] += self.tol_data[point]['tol_plus']
                        sixway_tol[3] += self.tol_data[point]['tol_minus']
                    elif move_dir == 'Y':
                        sixway_tol[1] += self.tol_data[point]['tol_plus']
                        sixway_tol[4] += self.tol_data[point]['tol_minus']
                    elif move_dir == 'Z':
                        sixway_tol[2] += self.tol_data[point]['tol_plus']
                        sixway_tol[5] += self.tol_data[point]['tol_minus']
                if point in self.pin_hole_data:
                    move_dir = self.pin_hole_data[point]['move_dir']
                    lmc_hole = self.pin_hole_data[point]['hole_size'] + self.pin_hole_data[point]['hole_size_tol_plus']
                    lmc_pin = self.pin_hole_data[point]['pin_size'] + self.pin_hole_data[point]['pin_size_tol_minus']
                    shift = (lmc_hole - lmc_pin) / 2
                    if move_dir == 'X':
                        sixway_tol[0] += shift + self.pin_hole_data[point]['positional_tol_plus']
                        sixway_tol[3] += -shift + self.pin_hole_data[point]['positional_tol_minus']
                    elif move_dir == 'Y':
                        sixway_tol[1] += shift + self.pin_hole_data[point]['positional_tol_plus']
                        sixway_tol[4] += -shift + self.pin_hole_data[point]['positional_tol_minus']
                    elif move_dir == 'Z':
                        sixway_tol[2] += shift + self.pin_hole_data[point]['positional_tol_plus']
                        sixway_tol[5] += -shift + self.pin_hole_data[point]['positional_tol_minus']
            self.sixway_total[part] = sixway_tol
        print("Sixway Total:", self.sixway_total)
        self.tol_cal_points()

    def tol_cal_points(self):
        dct = {}
        # 의존성 그래프 및 indegree 계산 (topological sort)
        dependency_graph = {point: [] for point in self.tol_data}
        indegree = {point: 0 for point in self.tol_data}
        for point, data in self.tol_data.items():
            link = data.get('point_link', 'NA')
            if link != 'NA' and link in self.tol_data:
                dependency_graph[link].append(point)
                indegree[point] += 1

        # indegree가 0인 항목부터 큐에 추가
        queue = [point for point, deg in indegree.items() if deg == 0]
        order = []
        while queue:
            current = queue.pop(0)
            order.append(current)
            for neighbor in dependency_graph[current]:
                indegree[neighbor] -= 1
                if indegree[neighbor] == 0:
                    queue.append(neighbor)

        if len(order) != len(self.tol_data):
            print("tol_data에 순환 참조 또는 미해결 의존성이 존재합니다!")
            return

        # 위상 정렬 순서에 따라 tolerance 계산
        for point in order:
            data = self.tol_data[point]
            move_dir = data['move_dir']
            if data['point_link'] == 'NA':
                # 해당 point가 속한 부품 찾기
                part = self.get_part_for_point(point)
                if part is None or part not in self.sixway_total:
                    print(f"{point}에 해당하는 부품을 찾지 못했습니다.")
                    continue
                if move_dir == 'X':
                    val = [self.sixway_total[part][0] + data['tol_plus'], self.sixway_total[part][3] + data['tol_minus']]
                elif move_dir == 'Y':
                    val = [self.sixway_total[part][1] + data['tol_plus'], self.sixway_total[part][4] + data['tol_minus']]
                elif move_dir == 'Z':
                    val = [self.sixway_total[part][2] + data['tol_plus'], self.sixway_total[part][5] + data['tol_minus']]
                else:
                    val = [data['tol_plus'], data['tol_minus']]
                dct[point] = val
            else:
                base = data['point_link']
                if base in dct:
                    dct[point] = [data['tol_plus'] + dct[base][0], data['tol_minus'] + dct[base][1]]
                else:
                    print(f"{point}의 연결된 기준({base}) 값이 계산되지 않았습니다.")
        print("--------------------------")
        print("Final Tolerance Calculation:", dct)

if __name__ == '__main__':
    # GLUT 초기화는 애플리케이션 시작 시 한 번만 호출합니다.
    glutInit(sys.argv)
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())
