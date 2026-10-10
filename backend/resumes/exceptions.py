class ResumeUploadError(Exception):
    pass


class UnsupportedFileTypeError(ResumeUploadError):
    pass


class FileTooLargeError(ResumeUploadError):
    pass


class CorruptedDocumentError(ResumeUploadError):
    pass


class EmptyDocumentError(ResumeUploadError):
    pass


class ScannedPDFError(ResumeUploadError):
    pass
