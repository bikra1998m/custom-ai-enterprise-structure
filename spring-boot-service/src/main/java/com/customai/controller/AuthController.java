package com.customai.controller;

import com.customai.dto.request.LoginRequest;
import com.customai.dto.request.RegisterRequest;
import com.customai.dto.response.ApiResponse;
import com.customai.dto.response.AuthResponse;
import com.customai.entity.User;
import com.customai.exception.CustomException;
import com.customai.repository.UserRepository;
import com.customai.service.AuditService;
import com.customai.util.JwtUtil;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/auth")
@RequiredArgsConstructor
@Tag(name = "Authentication", description = "Authentication API")
public class AuthController {

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtUtil jwtUtil;
    private final AuditService auditService;

    @PostMapping("/register")
    @ResponseStatus(HttpStatus.CREATED)
    @Operation(summary = "Register a new user")
    public ApiResponse<AuthResponse> register(@Valid @RequestBody RegisterRequest request) {
        // Check if username exists
        if (userRepository.existsByUsername(request.getUsername())) {
            throw new CustomException("Username already exists");
        }

        // Check if email exists
        if (userRepository.existsByEmail(request.getEmail())) {
            throw new CustomException("Email already exists");
        }

        // Create user
        User user = User.builder()
                .username(request.getUsername())
                .email(request.getEmail())
                .passwordHash(passwordEncoder.encode(request.getPassword()))
                .role("USER")
                .build();

        user = userRepository.save(user);

        // Generate token
        String token = jwtUtil.generateToken(user.getUsername(), user.getRole());

        return ApiResponse.success("Registration successful",
                AuthResponse.builder()
                        .token(token)
                        .username(user.getUsername())
                        .role(user.getRole())
                        .build());
    }

    @PostMapping("/login")
    @Operation(summary = "Login and get JWT token")
    public ApiResponse<AuthResponse> login(
            @Valid @RequestBody LoginRequest request,
            HttpServletRequest httpRequest) {

        User user = userRepository.findByUsername(request.getUsername())
                .orElseThrow(() -> {
                    auditService.logFailedLogin(request.getUsername(),
                            httpRequest.getRemoteAddr());
                    return new CustomException("Invalid credentials");
                });

        if (!passwordEncoder.matches(request.getPassword(), user.getPasswordHash())) {
            auditService.logFailedLogin(request.getUsername(),
                    httpRequest.getRemoteAddr());
            throw new CustomException("Invalid credentials");
        }

        if (!user.getIsActive()) {
            throw new CustomException("Account is disabled");
        }

        // Generate token
        String token = jwtUtil.generateToken(user.getUsername(), user.getRole());

        // Log successful login
        auditService.logLogin(user.getId(), httpRequest.getRemoteAddr());

        return ApiResponse.success("Login successful",
                AuthResponse.builder()
                        .token(token)
                        .username(user.getUsername())
                        .role(user.getRole())
                        .build());
    }

    @PostMapping("/refresh")
    @Operation(summary = "Refresh JWT token")
    public ApiResponse<AuthResponse> refresh(@RequestHeader("Authorization") String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            throw new CustomException("Invalid token");
        }

        String token = authHeader.substring(7);

        if (!jwtUtil.validateToken(token)) {
            throw new CustomException("Invalid or expired token");
        }

        String username = jwtUtil.extractUsername(token);
        String role = jwtUtil.extractRole(token);

        String newToken = jwtUtil.generateToken(username, role);

        return ApiResponse.success("Token refreshed",
                AuthResponse.builder()
                        .token(newToken)
                        .username(username)
                        .role(role)
                        .build());
    }
}