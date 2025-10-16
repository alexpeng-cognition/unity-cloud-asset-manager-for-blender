"""
Change detection module for Unity Cloud Asset Manager for Blender.
Compares FBX files and thumbnails to detect changes between versions.
"""

import os
import hashlib
from typing import List, Dict, Optional
from dataclasses import dataclass, field


@dataclass
class ChangeReport:
    """Report of changes detected between two asset versions."""
    
    geometry_changed: bool = False
    vertex_count_delta: int = 0
    face_count_delta: int = 0
    mesh_changes: List[str] = field(default_factory=list)
    
    material_changes: List[str] = field(default_factory=list)
    
    hierarchy_changes: List[str] = field(default_factory=list)
    
    thumbnail_changed: bool = False
    
    has_significant_changes: bool = False
    summary: str = ""
    
    error_message: Optional[str] = None
    comparison_successful: bool = True


def detect_fbx_changes(current_fbx_path: str, previous_fbx_path: str) -> ChangeReport:
    """
    Compare two FBX files and detect changes.
    
    Args:
        current_fbx_path: Path to the current FBX file
        previous_fbx_path: Path to the previous FBX file
        
    Returns:
        ChangeReport object with detected changes
    """
    report = ChangeReport()
    
    try:
        if not os.path.exists(current_fbx_path):
            report.comparison_successful = False
            report.error_message = f"Current FBX file not found: {current_fbx_path}"
            return report
            
        if not os.path.exists(previous_fbx_path):
            report.comparison_successful = False
            report.error_message = f"Previous FBX file not found: {previous_fbx_path}"
            return report
        
        try:
            import FbxCommon
            fbx_changes = _compare_fbx_with_sdk(current_fbx_path, previous_fbx_path)
            report.geometry_changed = fbx_changes.get('geometry_changed', False)
            report.vertex_count_delta = fbx_changes.get('vertex_count_delta', 0)
            report.face_count_delta = fbx_changes.get('face_count_delta', 0)
            report.mesh_changes = fbx_changes.get('mesh_changes', [])
            report.material_changes = fbx_changes.get('material_changes', [])
            report.hierarchy_changes = fbx_changes.get('hierarchy_changes', [])
        except ImportError:
            report = _compare_fbx_basic(current_fbx_path, previous_fbx_path, report)
        
        report.has_significant_changes = (
            report.geometry_changed or
            len(report.material_changes) > 0 or
            len(report.hierarchy_changes) > 0 or
            abs(report.vertex_count_delta) > 0 or
            abs(report.face_count_delta) > 0
        )
        
    except Exception as e:
        report.comparison_successful = False
        report.error_message = f"Error comparing FBX files: {str(e)}"
    
    return report


def _compare_fbx_basic(current_fbx_path: str, previous_fbx_path: str, report: ChangeReport) -> ChangeReport:
    """
    Basic FBX comparison using file size and hash.
    Used as fallback when FBX SDK is not available.
    """
    try:
        current_size = os.path.getsize(current_fbx_path)
        previous_size = os.path.getsize(previous_fbx_path)
        size_delta = current_size - previous_size
        
        current_hash = _calculate_file_hash(current_fbx_path)
        previous_hash = _calculate_file_hash(previous_fbx_path)
        
        files_identical = (current_hash == previous_hash)
        
        if not files_identical:
            report.geometry_changed = True
            report.has_significant_changes = True
            
            if abs(size_delta) > 1024:  # More than 1KB difference
                size_change_kb = size_delta / 1024
                if size_delta > 0:
                    report.mesh_changes.append(f"File size increased by ~{size_change_kb:.1f} KB")
                else:
                    report.mesh_changes.append(f"File size decreased by ~{abs(size_change_kb):.1f} KB")
        else:
            report.has_significant_changes = False
            
    except Exception as e:
        report.comparison_successful = False
        report.error_message = f"Error in basic FBX comparison: {str(e)}"
    
    return report


def _calculate_file_hash(file_path: str) -> str:
    """Calculate SHA256 hash of a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def _compare_fbx_with_sdk(current_fbx_path: str, previous_fbx_path: str) -> Dict:
    """
    Compare FBX files using FBX SDK (if available).
    This is a placeholder for advanced FBX analysis.
    
    Note: FBX SDK Python bindings are complex to set up and may not be
    available in all Blender environments. This function would need the
    Autodesk FBX SDK Python bindings to be installed.
    """
    raise ImportError("FBX SDK not available")


def detect_thumbnail_changes(current_thumbnail_path: str, previous_thumbnail_path: str) -> bool:
    """
    Compare two thumbnail images.
    
    Args:
        current_thumbnail_path: Path to the current thumbnail
        previous_thumbnail_path: Path to the previous thumbnail
        
    Returns:
        True if thumbnails are different, False otherwise
    """
    try:
        if not os.path.exists(current_thumbnail_path):
            return True  # Assume changed if current doesn't exist
            
        if not os.path.exists(previous_thumbnail_path):
            return True  # Assume changed if previous doesn't exist
        
        current_hash = _calculate_file_hash(current_thumbnail_path)
        previous_hash = _calculate_file_hash(previous_thumbnail_path)
        
        return current_hash != previous_hash
        
    except Exception:
        return True


def generate_change_summary(change_report: ChangeReport) -> str:
    """
    Generate a human-readable summary of changes.
    
    Args:
        change_report: ChangeReport object
        
    Returns:
        Human-readable summary string
    """
    if not change_report.comparison_successful:
        return f"⚠️ Change detection failed: {change_report.error_message}"
    
    if not change_report.has_significant_changes:
        return "✓ No significant changes detected. Files appear identical."
    
    summary_parts = ["Changes detected:"]
    
    if change_report.geometry_changed:
        summary_parts.append("\n• Geometry modified")
        
        if change_report.vertex_count_delta != 0:
            verb = "increased" if change_report.vertex_count_delta > 0 else "decreased"
            summary_parts.append(f"  - Vertex count {verb} by {abs(change_report.vertex_count_delta)}")
            
        if change_report.face_count_delta != 0:
            verb = "increased" if change_report.face_count_delta > 0 else "decreased"
            summary_parts.append(f"  - Face count {verb} by {abs(change_report.face_count_delta)}")
    
    if change_report.mesh_changes:
        summary_parts.append("\n• Mesh changes:")
        for change in change_report.mesh_changes[:5]:  # Limit to first 5
            summary_parts.append(f"  - {change}")
        if len(change_report.mesh_changes) > 5:
            summary_parts.append(f"  - ... and {len(change_report.mesh_changes) - 5} more")
    
    if change_report.material_changes:
        summary_parts.append("\n• Material changes:")
        for change in change_report.material_changes[:5]:  # Limit to first 5
            summary_parts.append(f"  - {change}")
        if len(change_report.material_changes) > 5:
            summary_parts.append(f"  - ... and {len(change_report.material_changes) - 5} more")
    
    if change_report.hierarchy_changes:
        summary_parts.append("\n• Hierarchy changes:")
        for change in change_report.hierarchy_changes[:5]:  # Limit to first 5
            summary_parts.append(f"  - {change}")
        if len(change_report.hierarchy_changes) > 5:
            summary_parts.append(f"  - ... and {len(change_report.hierarchy_changes) - 5} more")
    
    if change_report.thumbnail_changed:
        summary_parts.append("\n• Preview image changed")
    
    return "".join(summary_parts)
