// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract Minter {
    mapping(address => bool) public isMinter;
    address public admin;
    mapping(address => uint256) public balanceOf;

    function setup(address admin_) external {
        require(admin == address(0));
        admin = admin_;
        isMinter[admin_] = true;
    }

    function addMinter(address account) external {
        require(msg.sender == admin);
        isMinter[account] = true;
    }

    function mint(address to, uint256 amount) external {
        require(isMinter[msg.sender]);
        balanceOf[to] += amount;
    }
}
